"""Service catalog, service requests, and marketplace proposals (v2)."""
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from django.core.cache import cache
from django.db.models import Avg, Count, Exists, OuterRef
from rest_framework.response import Response

from core.audit import log_audit
from notifications.utils import notify
from .models import Proposal, SavedService, Service, ServiceRequest
from .serializers import ProposalSerializer, ServiceRequestSerializer, ServiceSerializer


class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and request.user.role == "admin"


class ServiceViewSet(viewsets.ModelViewSet):
    queryset = Service.objects.all().order_by("category", "title")
    serializer_class = ServiceSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset().annotate(
            avg_rating=Avg("reviews__rating"),
            reviews_count=Count("reviews", distinct=True))
        user = self.request.user
        if user.is_authenticated:
            qs = qs.annotate(saved_flag=Exists(
                SavedService.objects.filter(user=user, service=OuterRef("pk"))))
        category = self.request.query_params.get("category")
        q = self.request.query_params.get("q")
        if category:
            qs = qs.filter(category=category)
        if q:
            qs = qs.filter(title__icontains=q) | qs.filter(description__icontains=q)
        return qs

    # v55: 5-min cache, version-bumped on any admin write (never stale).
    def _bump(self):
        try: cache.incr("services:ver")
        except ValueError: cache.set("services:ver", 1, None)
    def perform_create(self, serializer):
        super().perform_create(serializer); self._bump()
    def perform_update(self, serializer):
        super().perform_update(serializer); self._bump()
    def perform_destroy(self, instance):
        super().perform_destroy(instance); self._bump()

    def list(self, request, *args, **kwargs):
        # Public catalog: cache anonymous list (is_saved is per-user).
        if not request.user.is_authenticated:
            key = f"services:list:v{cache.get('services:ver', 0)}:" + request.get_full_path()
            hit = cache.get(key)
            if hit is not None:
                resp = Response(hit)
                resp["Cache-Control"] = "public, max-age=300, stale-while-revalidate=600"
                return resp
            resp = super().list(request, *args, **kwargs)
            cache.set(key, resp.data, 300)
            resp["Cache-Control"] = "public, max-age=300, stale-while-revalidate=600"
            return resp
        return super().list(request, *args, **kwargs)

    def get_permissions(self):
        if self.action in ("save_toggle", "saved"):
            return [permissions.IsAuthenticated()]
        return super().get_permissions()

    @action(detail=True, methods=["post"], url_path="save")
    def save_toggle(self, request, pk=None):
        service = self.get_object()
        saved, created = SavedService.objects.get_or_create(
            user=request.user, service=service)
        if not created:
            saved.delete()
        return Response({"service": service.id, "is_saved": created})

    @action(detail=False, methods=["get"], url_path="saved")
    def saved(self, request):
        qs = Service.objects.filter(saved_by__user=request.user).order_by(
            "-saved_by__created_at")
        page = self.paginate_queryset(qs)
        serializer = self.get_serializer(page or qs, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class ServiceRequestViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = ServiceRequest.objects.select_related("user", "service").order_by("-created_at")
        if self.request.query_params.get("open") in ("true", "1"):
            # Marketplace: open (pending) requests anyone staff can bid on,
            # plus the owner's own pending requests.
            qs = qs.filter(status="pending")
            if user.role == "user":
                qs = qs.filter(user=user)
            return qs
        if user.role in ("admin", "technician"):
            return qs
        return qs.filter(user=user)

    def perform_create(self, serializer):
        sr = serializer.save(user=self.request.user)
        notify(sr.user, f"Service request submitted for '{sr.service.title}'.",
               "general", link="/marketplace")


class ProposalViewSet(viewsets.ModelViewSet):
    """Marketplace proposals (v2): technicians bid, request owner accepts."""
    serializer_class = ProposalSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Proposal.objects.select_related(
            "technician", "service_request", "service_request__service",
            "service_request__user").order_by("-created_at")
        sr = self.request.query_params.get("service_request")
        if sr:
            qs = qs.filter(service_request_id=sr)
        if user.role == "admin":
            return qs
        if user.role == "technician":
            return qs.filter(technician=user) | qs.filter(service_request__user=user)
        return qs.filter(service_request__user=user)

    def create(self, request, *args, **kwargs):
        if request.user.role not in ("technician", "admin"):
            return Response({"detail": "Only technicians can submit proposals."},
                            status=status.HTTP_403_FORBIDDEN)
        sr_id = request.data.get("service_request")
        sr = ServiceRequest.objects.filter(pk=sr_id).first()
        if not sr:
            return Response({"detail": "Valid service_request required."},
                            status=status.HTTP_400_BAD_REQUEST)
        if sr.user_id == request.user.id:
            return Response({"detail": "You cannot propose on your own request."},
                            status=status.HTTP_400_BAD_REQUEST)
        if sr.status != "pending":
            return Response({"detail": "This request is no longer open."},
                            status=status.HTTP_400_BAD_REQUEST)
        if Proposal.objects.filter(service_request=sr, technician=request.user).exists():
            return Response({"detail": "You already proposed on this request."},
                            status=status.HTTP_400_BAD_REQUEST)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        proposal = serializer.save(technician=request.user)
        notify(sr.user, f"New proposal on your '{sr.service.title}' request: "
                        f"${proposal.price} in {proposal.estimated_days} day(s).", "marketplace", link="/marketplace")
        log_audit(request.user, "proposal.create", "Proposal", proposal.pk,
                  f"request #{sr.pk} ${proposal.price}")
        return Response(ProposalSerializer(proposal).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        proposal = self.get_object()
        sr = proposal.service_request
        if sr.user_id != request.user.id and request.user.role != "admin":
            return Response({"detail": "Only the request owner can accept a proposal."},
                            status=status.HTTP_403_FORBIDDEN)
        if proposal.status != "pending":
            return Response({"detail": "Proposal is not pending."},
                            status=status.HTTP_400_BAD_REQUEST)
        proposal.status = "accepted"
        proposal.save()
        Proposal.objects.filter(service_request=sr).exclude(pk=proposal.pk) \
            .update(status="rejected")
        sr.status = "in_progress"
        sr.save()
        notify(proposal.technician, f"Your proposal for '{sr.service.title}' was accepted.", "marketplace", link="/marketplace")
        notify(sr.user, f"Proposal accepted for '{sr.service.title}'. Work is in progress.", "marketplace", link="/marketplace")
        log_audit(request.user, "proposal.accept", "Proposal", proposal.pk,
                  f"request #{sr.pk} -> in_progress")
        return Response(ProposalSerializer(proposal).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        proposal = self.get_object()
        sr = proposal.service_request
        if sr.user_id != request.user.id and request.user.role != "admin":
            return Response({"detail": "Only the request owner can reject a proposal."},
                            status=status.HTTP_403_FORBIDDEN)
        proposal.status = "rejected"
        proposal.save()
        notify(proposal.technician, f"Your proposal for '{sr.service.title}' was rejected.", "marketplace", link="/marketplace")
        log_audit(request.user, "proposal.reject", "Proposal", proposal.pk, f"request #{sr.pk}")
        return Response(ProposalSerializer(proposal).data)
