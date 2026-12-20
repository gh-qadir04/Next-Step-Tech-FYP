"""Dashboard stats (UC-8), contact form (UC-9), reviews, audit (v3 filters/CSV)."""
import csv

from django.core.cache import cache
from django.db import connection
from django.db.models import Q
from django.http import HttpResponse
from django.db.models import Count, Sum
from rest_framework import permissions, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from appointments.models import Appointment
from payments.models import Payment
from services.models import Service
from tickets.models import Ticket
from users.models import User
from .models import AuditLog, ContactMessage, Review
from .serializers import AuditLogSerializer, ContactMessageSerializer, ReviewSerializer


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def health(request):
    """GET /api/health/ — public system status (v7): API, database, AI.
    v55: payload cached 15s so keep-alive pings/status checks are instant
    and never queue behind a DB/AI probe."""
    hit = cache.get("health:v55")
    if hit is not None:
        resp = Response(hit); resp["Cache-Control"] = "public, max-age=15"; return resp
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        database = {"status": "operational", "engine": connection.vendor}
    except Exception:
        database = {"status": "unavailable", "engine": connection.vendor}
    try:
        from ai_assistant import ollama_client
        from ai_assistant.ollama_client import ollama_status
        ai = ollama_status()
    except Exception:
        ai = {"reachable": False, "model_available": False, "embed_available": False}
    payload = {
        "api": "operational",
        "database": database,
        "ai": {
            "status": "operational" if ai.get("model_available") else "fallback",
            "model": ai.get("model"), "reachable": ai.get("reachable", False),
            "embeddings": "operational" if ai.get("embed_available") else "keyword fallback",
            "cloud_configured": bool(__import__("django.conf", fromlist=["settings"]).settings.GEMINI_API_KEY),
            "cloud_last_error": ollama_client.CLOUD_LAST_ERROR,
        },
        "support_hours": "Mon-Sat, 9:00 AM - 6:00 PM (PKT)",
    }
    cache.set("health:v55", payload, 15)
    resp = Response(payload); resp["Cache-Control"] = "public, max-age=15"
    return resp


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dashboard_stats(request):
    """GET /api/dashboard/stats — admin overview: counts, tickets by
    status/priority, revenue, recent tickets."""
    if request.user.role != "admin":
        return Response({"detail": "Admin only."}, status=403)
    tickets = Ticket.objects.all()
    return Response({
        "counts": {
            "users": User.objects.count(),
            "services": Service.objects.count(),
            "tickets": tickets.count(),
            "open_tickets": tickets.filter(status="open").count(),
            "appointments": Appointment.objects.count(),
            "payments": Payment.objects.count(),
            "contact_messages": ContactMessage.objects.filter(handled=False).count(),
        },
        "tickets_by_status": list(
            tickets.values("status").annotate(count=Count("id")).order_by("status")),
        "tickets_by_priority": list(
            tickets.values("priority").annotate(count=Count("id")).order_by("priority")),
        "revenue": float(Payment.objects.filter(status="completed")
                         .aggregate(total=Sum("amount"))["total"] or 0),
        "recent_tickets": [
            {"id": t.id, "title": t.title, "status": t.status,
             "priority": t.priority, "user": t.user.name}
            for t in tickets.select_related("user").order_by("-created_at")[:5]
        ],
    })


class ContactMessageViewSet(viewsets.ModelViewSet):
    """Anyone can submit (UC-9); only admins list/mark handled."""
    queryset = ContactMessage.objects.all()
    serializer_class = ContactMessageSerializer

    def get_permissions(self):
        if self.action == "create":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        if self.request.user.is_authenticated and self.request.user.role == "admin":
            return ContactMessage.objects.all()
        return ContactMessage.objects.none()


class ReviewViewSet(viewsets.ModelViewSet):
    """Service reviews: anyone can read, logged-in users review a service
    once (posting again updates their review), owners/admin can delete."""
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        qs = Review.objects.select_related("user", "service").order_by("-created_at")
        service = self.request.query_params.get("service")
        if service:
            qs = qs.filter(service_id=service)
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review, created = Review.objects.update_or_create(
            user=request.user, service=serializer.validated_data["service"],
            defaults={"rating": serializer.validated_data["rating"],
                      "comment": serializer.validated_data.get("comment", "")})
        out = self.get_serializer(review)
        return Response(out.data, status=201 if created else 200)

    def perform_update(self, serializer):
        if serializer.instance.user != self.request.user and self.request.user.role != "admin":
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only edit your own review.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.user != self.request.user and self.request.user.role != "admin":
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only delete your own review.")
        instance.delete()


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dashboard_analytics(request):
    """GET /api/dashboard/analytics?days=7|30|90|all — advanced admin analytics (v9)."""
    if request.user.role != "admin":
        return Response({"detail": "Admin only."}, status=403)
    from datetime import timedelta
    from django.db.models.functions import TruncDate
    from django.utils import timezone
    from ai_assistant.models import AiChatHistory
    days_raw = (request.query_params.get("days") or "30").strip().lower()
    days = None if days_raw == "all" else (int(days_raw) if days_raw in ("7", "30", "90") else 30)
    since = timezone.now() - timedelta(days=days) if days else None
    def ranged(qs, field="created_at"):
        return qs.filter(**{f"{field}__gte": since}) if since else qs
    tickets = ranged(Ticket.objects.all())
    payments = ranged(Payment.objects.all(), "payment_date")
    ai = ranged(AiChatHistory.objects.all())
    daily_qs = (tickets.annotate(day=TruncDate("created_at")).values("day")
                .annotate(count=Count("id")).order_by("day"))
    revenue_by_service = list(
        payments.filter(status="completed", service__isnull=False)
        .values("service__title").annotate(total=Sum("amount"), count=Count("id"))
        .order_by("-total"))
    resolved = [t for t in tickets if t.resolved_at]
    resolution_hours = [round((t.resolved_at - t.created_at).total_seconds() / 3600, 2) for t in resolved]
    sla_total = tickets.filter(sla_due_at__isnull=False).count()
    sla_met = sum(1 for t in tickets if t.sla_due_at and (
        (t.resolved_at and t.resolved_at <= t.sla_due_at) or
        (not t.resolved_at and t.status not in ("resolved", "closed") and not t.is_overdue)))
    # First staff response from comments where data exists.
    response_hours = []
    for t in tickets.prefetch_related("comments__author")[:500]:
        staff = [c for c in t.comments.all() if c.author.role in ("admin", "technician")]
        if staff:
            response_hours.append(round((staff[0].created_at - t.created_at).total_seconds() / 3600, 2))
    return Response({
        "range_days": days or "all",
        "tickets_by_status": list(tickets.values("status").annotate(count=Count("id")).order_by("status")),
        "tickets_by_priority": list(tickets.values("priority").annotate(count=Count("id")).order_by("priority")),
        "tickets_by_category": list(tickets.values("auto_category").annotate(count=Count("id")).order_by("-count")),
        "revenue_total": float(payments.filter(status="completed").aggregate(t=Sum("amount"))["t"] or 0),
        "revenue_by_service": [{"service": r["service__title"], "total": float(r["total"] or 0), "count": r["count"]} for r in revenue_by_service],
        "appointments_by_status": list(ranged(Appointment.objects.all(), "created_at").values("status").annotate(count=Count("id")).order_by("status")) if hasattr(Appointment, "created_at") else list(Appointment.objects.values("status").annotate(count=Count("id")).order_by("status")),
        "users_by_role": list(User.objects.values("role").annotate(count=Count("id")).order_by("role")),
        "tickets_daily": [{"date": str(r["day"]), "count": r["count"]} for r in daily_qs],
        "tickets_last_7_days": [{"date": str(r["day"]), "count": r["count"]} for r in daily_qs],
        "overdue_tickets": sum(1 for t in tickets.exclude(status__in=["resolved", "closed"]) if t.is_overdue),
        "sla_compliance_percent": round(100 * sla_met / sla_total, 1) if sla_total else None,
        "avg_resolution_hours": round(sum(resolution_hours) / len(resolution_hours), 2) if resolution_hours else None,
        "avg_first_response_hours": round(sum(response_hours) / len(response_hours), 2) if response_hours else None,
        "ai_usage": {"total": ai.count(),
                     "by_source": list(ai.values("source").annotate(count=Count("id")).order_by("-count")),
                     "helpful": ai.filter(feedback="helpful").count(),
                     "not_helpful": ai.filter(feedback="not_helpful").count()},
        "payments_by_status": list(payments.values("status").annotate(count=Count("id")).order_by("status")),
    })


def _audit_queryset(request):
    qs = AuditLog.objects.select_related("actor").order_by("-created_at")
    action = (request.query_params.get("action") or "").strip()
    actor = (request.query_params.get("actor") or "").strip()
    search = (request.query_params.get("search") or "").strip()
    if action:
        qs = qs.filter(action__icontains=action)
    if actor:
        qs = qs.filter(Q(actor__name__icontains=actor)
                       | Q(actor__email__icontains=actor))
    if search:
        qs = qs.filter(Q(action__icontains=search) | Q(entity__icontains=search)
                       | Q(detail__icontains=search))
    return qs


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def audit_list(request):
    """GET /api/audit/?action=&actor=&search= — admin audit trail (v3)."""
    if request.user.role != "admin":
        return Response({"detail": "Admin only."}, status=403)
    qs = _audit_queryset(request)[:500]
    return Response(AuditLogSerializer(qs, many=True).data)


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def audit_export(request):
    """GET /api/audit/export.csv — admin CSV export (same filters)."""
    if request.user.role != "admin":
        return Response({"detail": "Admin only."}, status=403)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="audit-log.csv"'
    writer = csv.writer(response)
    writer.writerow(["created_at", "actor", "action", "entity", "entity_id", "detail"])
    for row in _audit_queryset(request)[:5000]:
        writer.writerow([row.created_at.isoformat(),
                         row.actor.name if row.actor else "", row.action,
                         row.entity, row.entity_id or "", row.detail])
    return response


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def analytics_export(request):
    """GET /api/dashboard/analytics/export.csv — admin analytics CSV."""
    if request.user.role != "admin":
        return Response({"detail": "Admin only."}, status=403)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="analytics.csv"'
    writer = csv.writer(response)
    writer.writerow(["section", "label", "value"])
    tickets = Ticket.objects.all()
    for label, count in [("total", tickets.count()),
                         ("open", tickets.filter(status="open").count()),
                         ("resolved", tickets.filter(status="resolved").count()),
                         ("closed", tickets.filter(status="closed").count())]:
        writer.writerow(["tickets", label, count])
    for row in tickets.values("status").annotate(count=Count("id")):
        writer.writerow(["tickets_by_status", row["status"], row["count"]])
    for row in tickets.values("priority").annotate(count=Count("id")):
        writer.writerow(["tickets_by_priority", row["priority"], row["count"]])
    for row in tickets.values("auto_category").annotate(count=Count("id")):
        writer.writerow(["tickets_by_category", row["auto_category"], row["count"]])
    revenue = Payment.objects.filter(status="completed") \
        .aggregate(total=Sum("amount"))["total"] or 0
    writer.writerow(["revenue_pkr", "completed_total", revenue])
    for row in User.objects.values("role").annotate(count=Count("id")):
        writer.writerow(["users_by_role", row["role"], row["count"]])
    return response


PERMISSION_MATRIX = [
    {"capability": "Browse services & knowledge base", "user": True, "technician": True, "admin": True},
    {"capability": "Create & track own tickets", "user": True, "technician": True, "admin": True},
    {"capability": "Book appointments & pay (NayaPay manual)", "user": True, "technician": True, "admin": True},
    {"capability": "AI Assistant & live chat", "user": True, "technician": True, "admin": True},
    {"capability": "Work assigned/open tickets & internal notes", "user": False, "technician": True, "admin": True},
    {"capability": "Assign tickets to technicians", "user": False, "technician": False, "admin": True},
    {"capability": "Verify NayaPay payments", "user": False, "technician": False, "admin": True},
    {"capability": "Manage services, knowledge & users", "user": False, "technician": False, "admin": True},
    {"capability": "Analytics, audit log & export center", "user": False, "technician": False, "admin": True},
]


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def permissions_matrix(request):
    """GET /api/dashboard/permissions — admin role capability matrix (v9)."""
    if request.user.role != "admin":
        return Response({"detail": "Admin only."}, status=403)
    return Response({"roles": ["user", "technician", "admin"], "matrix": PERMISSION_MATRIX})


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def export_center(request, kind):
    """GET /api/dashboard/exports/<kind>.csv — admin export center (v9)."""
    if request.user.role != "admin":
        return Response({"detail": "Admin only."}, status=403)
    if kind == "analytics":
        return analytics_export(request._request)
    if kind == "audit":
        return audit_export(request._request)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{kind}.csv"'
    writer = csv.writer(response)
    if kind == "tickets":
        writer.writerow(["id", "title", "customer", "status", "priority", "category", "assigned_to", "sla_due_at", "created_at"])
        for t in Ticket.objects.select_related("user", "assigned_to").order_by("-created_at")[:5000]:
            writer.writerow([t.pk, t.title, t.user.name, t.status, t.priority, t.auto_category,
                             t.assigned_to.name if t.assigned_to else "",
                             t.sla_due_at.isoformat() if t.sla_due_at else "", t.created_at.isoformat()])
    elif kind == "payments":
        writer.writerow(["id", "reference", "customer", "service", "amount_pkr", "method", "status", "transaction_id", "payment_date"])
        for pay in Payment.objects.select_related("user", "service").order_by("-payment_date")[:5000]:
            writer.writerow([pay.pk, pay.reference, pay.user.name,
                             pay.service.title if pay.service else "", pay.amount,
                             pay.method, pay.status, pay.transaction_id or "",
                             pay.payment_date.isoformat()])
    elif kind == "users":
        writer.writerow(["id", "name", "email", "role", "is_active", "date_joined"])
        for u in User.objects.order_by("id")[:5000]:
            writer.writerow([u.pk, u.name, u.email, u.role, u.is_active,
                             u.date_joined.isoformat() if u.date_joined else ""])
    else:
        return Response({"detail": "Unknown export. Use tickets, payments, users, audit or analytics."}, status=404)
    return response


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dashboard_summary(request):
    """GET /api/dashboard/summary — role-aware dashboard cards (v2.1).

    user: own tickets/appointments/payments/unread/AI chats.
    technician: assigned + open-unassigned queue, overdue assigned, proposals.
    admin: platform totals + overdue + unhandled contact messages.
    """
    from ai_assistant.models import AiChatHistory
    from notifications.models import Notification
    from services.models import Proposal, ServiceRequest

    user = request.user
    unread = Notification.objects.filter(user=user, is_read=False).count()
    if user.role == "admin":
        tickets = Ticket.objects.all()
        cards = {
            "users": User.objects.count(),
            "tickets": tickets.count(),
            "open_tickets": tickets.filter(status="open").count(),
            "overdue_tickets": sum(1 for t in tickets.exclude(
                status__in=["resolved", "closed"]) if t.is_overdue),
            "appointments": Appointment.objects.count(),
            "revenue": float(Payment.objects.filter(status="completed")
                             .aggregate(total=Sum("amount"))["total"] or 0),
            "pending_proposals": Proposal.objects.filter(status="pending").count(),
            "unhandled_contact": ContactMessage.objects.filter(handled=False).count(),
            "unread_notifications": unread,
        }
    elif user.role == "technician":
        assigned = Ticket.objects.filter(assigned_to=user)
        cards = {
            "assigned_to_me": assigned.exclude(status__in=["resolved", "closed"]).count(),
            "open_unassigned": Ticket.objects.filter(
                status="open", assigned_to__isnull=True).count(),
            "overdue_assigned": sum(1 for t in assigned.exclude(
                status__in=["resolved", "closed"]) if t.is_overdue),
            "resolved_by_me": assigned.filter(status__in=["resolved", "closed"]).count(),
            "my_proposals": Proposal.objects.filter(technician=user).count(),
            "accepted_proposals": Proposal.objects.filter(
                technician=user, status="accepted").count(),
            "open_requests": ServiceRequest.objects.filter(status="pending").count(),
            "unread_notifications": unread,
        }
    else:
        mine = Ticket.objects.filter(user=user)
        cards = {
            "my_tickets": mine.count(),
            "open_tickets": mine.filter(status__in=["open", "in_progress"]).count(),
            "overdue_tickets": sum(1 for t in mine.exclude(
                status__in=["resolved", "closed"]) if t.is_overdue),
            "appointments": Appointment.objects.filter(user=user).count(),
            "payments": Payment.objects.filter(user=user).count(),
            "service_requests": ServiceRequest.objects.filter(user=user).count(),
            "ai_chats": AiChatHistory.objects.filter(user=user).count(),
            "unread_notifications": unread,
        }
    return Response({"role": user.role, "cards": cards})
