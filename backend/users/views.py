"""Auth endpoints: register, login (JWT), profile, password change/reset,
and admin user management (v3 professional)."""
from django.conf import settings

from core.emailing import send_email
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
import hashlib
import json
import re
import secrets
import urllib.parse
import urllib.request
from datetime import timedelta
from urllib.parse import urlparse

from django.core.validators import validate_email
from django.utils import timezone

from django.db.models import Q
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .serializers import AdminUserSerializer, RegisterSerializer, UserSerializer


def _tokens_for(user):
    refresh = RefreshToken.for_user(user)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


class LoginThrottle(ScopedRateThrottle):
    scope = "login"


class PasswordResetThrottle(ScopedRateThrottle):
    scope = "password_reset"


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([LoginThrottle])
def register(request):
    """POST /api/auth/register — create a client account, return JWT tokens."""
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    return Response(
        {"user": UserSerializer(user, context={"request": request}).data, "tokens": _tokens_for(user)},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([LoginThrottle])
def login(request):
    """POST /api/auth/login — email + password, return JWT tokens."""
    email = request.data.get("email", "")
    password = request.data.get("password", "")
    user = authenticate(request, username=email, password=password)
    if user is None:
        return Response(
            {"detail": "Invalid email or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    return Response({"user": UserSerializer(user, context={"request": request}).data, "tokens": _tokens_for(user)})


@api_view(["GET", "PATCH"])
@permission_classes([permissions.IsAuthenticated])
def me(request):
    """GET/PATCH /api/auth/me — current user profile (v4.1).

    Editable: name, phone, company, address, bio, email_notifications,
    avatar upload (multipart, image <=2 MB), avatar_remove=true.
    Email change needs current_password and must stay unique.
    Role is read-only.
    """
    if request.method == "PATCH":
        data = request.data.copy()
        new_email = (data.pop("email", [""])[0]
                     if hasattr(data, "getlist") else data.pop("email", "")) or ""
        if isinstance(new_email, list):
            new_email = new_email[0] if new_email else ""
        new_email = str(new_email).strip().lower()
        current_password = data.pop("current_password", "")
        if isinstance(current_password, list):
            current_password = current_password[0] if current_password else ""
        avatar_remove = data.pop("avatar_remove", "")
        if isinstance(avatar_remove, list):
            avatar_remove = avatar_remove[0] if avatar_remove else ""
        if new_email and new_email != request.user.email.lower():
            from django.core.exceptions import ValidationError as DjValidationError
            from django.core.validators import validate_email
            try:
                validate_email(new_email)
            except DjValidationError:
                return Response({"detail": "Enter a valid email address."},
                                status=status.HTTP_400_BAD_REQUEST)
            if not request.user.check_password(str(current_password)):
                return Response(
                    {"detail": "Current password is required to change email."},
                    status=status.HTTP_400_BAD_REQUEST)
            if User.objects.filter(email__iexact=new_email) \
                    .exclude(pk=request.user.pk).exists():
                return Response({"detail": "That email is already registered."},
                                status=status.HTTP_400_BAD_REQUEST)
        avatar_upload = request.FILES.get("avatar")
        avatar_data_uri = ""
        if avatar_upload:
            import base64
            avatar_upload.seek(0)
            avatar_data_uri = ("data:" + (avatar_upload.content_type or "image/png")
                               + ";base64," + base64.b64encode(avatar_upload.read()).decode())
            avatar_upload.seek(0)
        serializer = UserSerializer(request.user, data=data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        old_avatar = request.user.avatar
        serializer.save()
        if avatar_data_uri:
            request.user.avatar_data = avatar_data_uri
            request.user.save(update_fields=["avatar_data"])
        if str(avatar_remove).lower() in ("true", "1", "yes"):
            if request.user.avatar:
                request.user.avatar.delete(save=False)
            request.user.avatar = None
            request.user.avatar_data = ""
            request.user.save(update_fields=["avatar", "avatar_data"])
        elif "avatar" in data and old_avatar and old_avatar.name != \
                (request.user.avatar.name if request.user.avatar else ""):
            old_avatar.delete(save=False)
        if new_email and new_email != request.user.email.lower():
            request.user.email = new_email
            request.user.save(update_fields=["email"])
        request.user.refresh_from_db()
        return Response(UserSerializer(request.user, context={"request": request}).data)
    return Response(UserSerializer(request.user, context={"request": request}).data)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def change_password(request):
    """POST /api/auth/change-password {current_password, new_password}."""
    current = request.data.get("current_password", "")
    new = request.data.get("new_password", "")
    if not request.user.check_password(current):
        return Response({"detail": "Current password is incorrect."},
                        status=status.HTTP_400_BAD_REQUEST)
    try:
        validate_password(new, user=request.user)
    except ValidationError as exc:
        return Response({"detail": " ".join(exc.messages)},
                        status=status.HTTP_400_BAD_REQUEST)
    request.user.set_password(new)
    request.user.save()
    return Response({"detail": "Password changed. Please log in again."})


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([PasswordResetThrottle])
def forgot_password(request):
    """POST /api/auth/forgot-password {email}.

    Always returns the same message (no user enumeration). If the account
    exists, a reset link is emailed — in development the email is printed
    to the backend terminal by Django's console email backend.
    """
    email = (request.data.get("email") or "").strip()
    user = User.objects.filter(email__iexact=email, is_active=True).first()
    reset_link = None
    if user:
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        # Use the actual local frontend origin (5173, 5174, ...) when it is
        # a localhost origin; otherwise fall back to FRONTEND_URL.
        origin = request.headers.get("Origin", "")
        parsed = urlparse(origin)
        base = origin if parsed.hostname in ("127.0.0.1", "localhost") else settings.FRONTEND_URL
        link = f"{base}/reset-password?uid={uid}&token={token}"
        reset_link = link
        send_email(
            "Reset your Next Step Tech password",
            "Hello,\n\nUse this link within 1 hour to reset your password:\n"
            f"{link}\n\nIf you did not request this, ignore this email.",
            user.email, fail_silently=True)
    data = {"detail": "If that email is registered, a password reset "
                      "link has been sent."}
    # Local demo only: with the console email backend there is no inbox, so
    # in DEBUG return the link for the page to show. Never do this with a
    # real SMTP backend or in production (DEBUG=False).
    if reset_link and settings.DEBUG and "console" in settings.EMAIL_BACKEND:
        data["reset_link"] = reset_link
        data["detail"] = ("Local demo mode: use the reset link below "
                          "(it is also printed in the backend terminal).")
    return Response(data)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([PasswordResetThrottle])
def reset_password(request):
    """POST /api/auth/reset-password {uid, token, new_password}."""
    uid = request.data.get("uid", "")
    token = request.data.get("token", "")
    new = request.data.get("new_password", "")
    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=user_id)
    except Exception:
        return Response({"detail": "This reset link is invalid or has expired."},
                        status=status.HTTP_400_BAD_REQUEST)
    if not default_token_generator.check_token(user, token):
        return Response({"detail": "This reset link is invalid or has expired."},
                        status=status.HTTP_400_BAD_REQUEST)
    try:
        validate_password(new, user=user)
    except ValidationError as exc:
        return Response({"detail": " ".join(exc.messages)},
                        status=status.HTTP_400_BAD_REQUEST)
    user.set_password(new)
    user.save()
    return Response({"detail": "Password reset. You can now log in."})


class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == User.ROLE_ADMIN


class UserViewSet(viewsets.ModelViewSet):
    """Admin-only user management: list/search, change role, activate/deactivate.

    Guards: an admin cannot deactivate themselves, and the last active
    admin cannot be deactivated or demoted.
    """
    serializer_class = AdminUserSerializer
    permission_classes = [IsAdmin]

    def get_queryset(self):
        qs = User.objects.all().order_by("-date_joined")
        search = (self.request.query_params.get("search") or "").strip()
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(email__icontains=search)
                           | Q(username__icontains=search))
        role = self.request.query_params.get("role")
        if role:
            qs = qs.filter(role=role)
        return qs

    def _guard(self, target, data):
        deactivating = data.get("is_active") is False and target.is_active
        demoting = ("role" in data and target.role == User.ROLE_ADMIN
                    and data.get("role") != User.ROLE_ADMIN)
        if deactivating and target.pk == self.request.user.pk:
            return "You cannot deactivate your own account."
        if (deactivating or demoting) and target.role == User.ROLE_ADMIN:
            others = User.objects.filter(role=User.ROLE_ADMIN, is_active=True) \
                .exclude(pk=target.pk).count()
            if others == 0:
                return "Cannot remove the last active admin."
        return None

    def update(self, request, *args, **kwargs):
        target = self.get_object()
        problem = self._guard(target, request.data)
        if problem:
            return Response({"detail": problem},
                            status=status.HTTP_400_BAD_REQUEST)
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        target = self.get_object()
        problem = self._guard(target, {"is_active": False})
        if problem:
            return Response({"detail": problem},
                            status=status.HTTP_400_BAD_REQUEST)
        target.is_active = False
        target.save()
        return Response({"detail": "User deactivated."})


class TechnicianListView(generics.ListAPIView):
    """List technicians (used by the admin ticket-assignment dropdown)."""
    queryset = User.objects.filter(role=User.ROLE_TECHNICIAN,
                                   is_active=True).order_by("name")
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]


# --- v19: Google Sign-In + Gmail code login ---

class EmailCodeThrottle(ScopedRateThrottle):
    scope = "email_code"


def _get_or_create_social_user(email, name=""):
    email = email.strip().lower()
    user = User.objects.filter(email__iexact=email).first()
    if user:
        return user
    base = re.sub(r"[^a-z0-9_]", "", email.split("@")[0].lower()) or "user"
    username, n = base, 1
    while User.objects.filter(username=username).exists():
        n += 1
        username = f"{base}{n}"
    user = User(username=username, email=email,
                name=(name or email.split("@")[0]).strip()[:150],
                role=User.ROLE_USER)
    user.set_unusable_password()
    user.save()
    return user


def _auth_response(request, user):
    return Response({"user": UserSerializer(user, context={"request": request}).data,
                     "tokens": _tokens_for(user)})


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([LoginThrottle])
def google_login(request):
    """POST /api/auth/google {credential} — verify Google ID token."""
    client_id = getattr(settings, "GOOGLE_CLIENT_ID", "")
    if not client_id:
        return Response({"detail": "Google sign-in is not configured yet."},
                        status=status.HTTP_503_SERVICE_UNAVAILABLE)
    credential = (request.data.get("credential") or "").strip()
    if not credential:
        return Response({"detail": "Google credential is required."},
                        status=status.HTTP_400_BAD_REQUEST)
    try:
        url = ("https://oauth2.googleapis.com/tokeninfo?id_token="
               + urllib.parse.quote(credential))
        with urllib.request.urlopen(url, timeout=10) as resp:
            info = json.loads(resp.read().decode())
    except Exception:
        return Response({"detail": "Invalid Google credential."},
                        status=status.HTTP_400_BAD_REQUEST)
    if info.get("aud") != client_id:
        return Response({"detail": "Google credential was not issued for this app."},
                        status=status.HTTP_400_BAD_REQUEST)
    if str(info.get("email_verified")).lower() != "true" or not info.get("email"):
        return Response({"detail": "Google email is not verified."},
                        status=status.HTTP_400_BAD_REQUEST)
    user = _get_or_create_social_user(info["email"], info.get("name", ""))
    if not user.is_active:
        return Response({"detail": "This account is disabled."},
                        status=status.HTTP_403_FORBIDDEN)
    return _auth_response(request, user)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([EmailCodeThrottle])
def email_code_request(request):
    """POST /api/auth/email-code/request {email} — send 6-digit code."""
    from .models import EmailLoginCode
    email = (request.data.get("email") or "").strip().lower()
    try:
        validate_email(email)
    except Exception:
        return Response({"detail": "Enter a valid email address."},
                        status=status.HTTP_400_BAD_REQUEST)
    code = f"{secrets.randbelow(1000000):06d}"
    EmailLoginCode.objects.create(
        email=email,
        code_hash=hashlib.sha256(f"{email}:{code}".encode()).hexdigest(),
        expires_at=timezone.now() + timedelta(minutes=10))
    try:
        send_email("Your Next Step Tech login code",
                   f"Your login code is {code}. It expires in 10 minutes.\n"
                   "If you did not request it, ignore this email.",
                   email, fail_silently=False)
    except Exception:
        return Response({"detail": "Could not send the code. Check email settings."},
                        status=status.HTTP_503_SERVICE_UNAVAILABLE)
    data = {"detail": "If that email can receive mail, a 6-digit code has been sent."}
    if (settings.DEBUG and "console" in settings.EMAIL_BACKEND
            and not getattr(settings, "BREVO_API_KEY", "")):
        data["dev_code"] = code
    return Response(data)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
@throttle_classes([EmailCodeThrottle])
def email_code_verify(request):
    """POST /api/auth/email-code/verify {email, code} — login with code."""
    from .models import EmailLoginCode
    email = (request.data.get("email") or "").strip().lower()
    code = (request.data.get("code") or "").strip()
    row = (EmailLoginCode.objects.filter(email=email, used_at__isnull=True)
           .order_by("-created_at").first())
    if not row or row.expires_at < timezone.now():
        return Response({"detail": "Code expired. Request a new code."},
                        status=status.HTTP_400_BAD_REQUEST)
    if row.attempts >= 5:
        return Response({"detail": "Too many attempts. Request a new code."},
                        status=status.HTTP_400_BAD_REQUEST)
    expected = hashlib.sha256(f"{email}:{code}".encode()).hexdigest()
    if not secrets.compare_digest(expected, row.code_hash):
        row.attempts += 1
        row.save(update_fields=["attempts"])
        return Response({"detail": "Invalid code."},
                        status=status.HTTP_400_BAD_REQUEST)
    row.used_at = timezone.now()
    row.save(update_fields=["used_at"])
    user = _get_or_create_social_user(email)
    if not user.is_active:
        return Response({"detail": "This account is disabled."},
                        status=status.HTTP_403_FORBIDDEN)
    return _auth_response(request, user)
