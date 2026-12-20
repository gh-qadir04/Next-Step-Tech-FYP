"""Ticket API (UC-5, v2.1): CRUD, workflow, comments, attachments,
search/filter/sort, SLA-overdue notifications on list/detail fetch.

Query params on GET /api/tickets/:
  ?search=wifi            title / description / owner name contains
  ?status=open            open|in_progress|resolved|closed
  ?priority=high          low|medium|high|critical
  ?category=Network       auto_category
  ?ordering=-created_at   created_at|-created_at|priority|-priority|
                          sla_due_at|-sla_due_at  (priority = urgency rank)
Attachments: POST /api/tickets/{id}/attachments/ (multipart, field "file"),
GET same URL lists them. Owner/staff only (the queryset already hides other
users' tickets, so another user gets 404). Images/PDF/TXT, max 5 MB.
"""
import csv
import os

from django.db.models import Case, IntegerField, Q, Value, When
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from django.http import HttpResponse
from rest_framework.response import Response

from core.audit import log_audit
from notifications.utils import notify
from .models import InternalNote, Ticket, TicketAttachment, TicketRating
from .overdue import notify_overdue, notify_overdue_for
from .serializers import (InternalNoteSerializer, TicketAttachmentSerializer,
                          TicketCommentSerializer, TicketRatingSerializer,
                          TicketSerializer)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".pdf", ".txt"}
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
PRIORITY_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}
ORDERINGS = {"created_at", "-created_at", "priority", "-priority",
             "sla_due_at", "-sla_due_at"}


class TicketViewSet(viewsets.ModelViewSet):
    serializer_class = TicketSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Ticket.objects.select_related("user", "service", "assigned_to") \
            .prefetch_related("comments", "attachments", "internal_notes")
        if user.role == "admin":
            pass
        elif user.role == "technician":
            qs = qs.filter(Q(assigned_to=user) | Q(status="open"))
        else:
            qs = qs.filter(user=user)
        params = self.request.query_params
        if params.get("status"):
            qs = qs.filter(status=params["status"])
        if params.get("priority"):
            qs = qs.filter(priority=params["priority"])
        if params.get("category"):
            qs = qs.filter(auto_category=params["category"])
        search = (params.get("search") or "").strip()
        if search:
            qs = qs.filter(Q(title__icontains=search)
                           | Q(description__icontains=search)
                           | Q(user__name__icontains=search))
        ordering = params.get("ordering") or "-created_at"
        if ordering not in ORDERINGS:
            ordering = "-created_at"
        if ordering.lstrip("-") == "priority":
            qs = qs.annotate(_rank=Case(
                *[When(priority=k, then=Value(v)) for k, v in PRIORITY_RANK.items()],
                default=Value(1), output_field=IntegerField()))
            ordering = "-_rank" if ordering.startswith("-") else "_rank"
        return qs.order_by(ordering)

    def list(self, request, *args, **kwargs):
        # Deduped SLA-overdue notifications (max 1 unread/ticket/day/recipient).
        notify_overdue_for(self.filter_queryset(self.get_queryset())[:200])
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        notify_overdue(self.get_object())
        return super().retrieve(request, *args, **kwargs)

    def perform_create(self, serializer):
        ticket = serializer.save(user=self.request.user)
        log_audit(self.request.user, "ticket.create", "Ticket", ticket.pk, ticket.title)
        notify(ticket.user, f"Ticket #{ticket.pk} '{ticket.title}' created.",
               "ticket", link=f"/tickets/{ticket.pk}")

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        """Admin assigns a ticket to a technician (or to themselves)."""
        ticket = self.get_object()
        if request.user.role != "admin":
            return Response({"detail": "Only admins can assign tickets."},
                            status=status.HTTP_403_FORBIDDEN)
        tech_id = request.data.get("technician_id")
        from users.models import User
        tech = User.objects.filter(pk=tech_id, role="technician").first()
        if not tech:
            return Response({"detail": "Valid technician_id required."},
                            status=status.HTTP_400_BAD_REQUEST)
        ticket.assigned_to = tech
        ticket.status = "in_progress"
        ticket.save()
        log_audit(request.user, "ticket.assign", "Ticket", ticket.pk, f"assigned to {tech.name}")
        notify(tech, f"Ticket #{ticket.pk} assigned to you.", "ticket", link=f"/tickets/{ticket.pk}")
        notify(ticket.user, f"Ticket #{ticket.pk} is now In Progress.", "ticket", link=f"/tickets/{ticket.pk}")
        return Response(TicketSerializer(ticket, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def set_status(self, request, pk=None):
        """Change status; setting resolved/closed stamps resolved_at."""
        ticket = self.get_object()
        new_status = request.data.get("status")
        if new_status not in dict(Ticket._meta.get_field("status").choices):
            return Response({"detail": "Invalid status."},
                            status=status.HTTP_400_BAD_REQUEST)
        ticket.status = new_status
        if new_status in ("resolved", "closed"):
            ticket.resolved_at = timezone.now()
        ticket.save()
        log_audit(request.user, "ticket.status", "Ticket", ticket.pk, f"status -> {new_status}")
        notify(ticket.user, f"Ticket #{ticket.pk} status changed to {new_status}.",
               "ticket", link=f"/tickets/{ticket.pk}")
        return Response(TicketSerializer(ticket, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def comment(self, request, pk=None):
        """Add a comment to a ticket."""
        ticket = self.get_object()
        serializer = TicketCommentSerializer(
            data={**request.data, "ticket": ticket.pk})
        serializer.is_valid(raise_exception=True)
        serializer.save(ticket=ticket, author=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


    @action(detail=True, methods=["post"])
    def rate(self, request, pk=None):
        """Customer satisfaction rating 1-5 after resolved/closed (v3)."""
        ticket = self.get_object()
        if ticket.user_id != request.user.pk:
            return Response({"detail": "Only the ticket owner can rate it."},
                            status=status.HTTP_403_FORBIDDEN)
        if ticket.status not in ("resolved", "closed"):
            return Response({"detail": "You can rate a ticket after it is resolved."},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            score = int(request.data.get("score"))
        except (TypeError, ValueError):
            score = 0
        if score < 1 or score > 5:
            return Response({"detail": "Score must be between 1 and 5."},
                            status=status.HTTP_400_BAD_REQUEST)
        rating, _ = TicketRating.objects.update_or_create(
            ticket=ticket, defaults={"user": request.user, "score": score,
                                     "comment": request.data.get("comment", "")})
        log_audit(request.user, "ticket.rate", "Ticket", ticket.pk, f"{score}/5")
        return Response(TicketRatingSerializer(rating).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post"], url_path="internal-notes")
    def internal_notes(self, request, pk=None):
        """Staff-only internal notes; customers get 403 and never see them."""
        ticket = self.get_object()
        if request.user.role not in ("admin", "technician"):
            return Response({"detail": "Internal notes are staff only."},
                            status=status.HTTP_403_FORBIDDEN)
        if request.method == "GET":
            return Response(InternalNoteSerializer(
                ticket.internal_notes.all(), many=True).data)
        body = (request.data.get("body") or "").strip()
        if not body:
            return Response({"detail": "Note text is required."},
                            status=status.HTTP_400_BAD_REQUEST)
        note = InternalNote.objects.create(ticket=ticket, author=request.user,
                                           body=body)
        return Response(InternalNoteSerializer(note).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def smart(self, request, pk=None):
        """GET /api/tickets/{id}/smart/ — smart summary + suggestions (v9).

        Keyword classifier always works. Phi-3 summary only when Ollama is
        reachable and ?ai=1 is passed (it can take ~1 minute on the demo PC);
        otherwise an honest keyword summary is returned immediately.
        """
        ticket = self.get_object()
        from .classifier import classify_ticket
        category, priority = classify_ticket(ticket.title, ticket.description)
        from users.models import User
        techs = list(User.objects.filter(role="technician", is_active=True))
        suggested = None
        if techs:
            def load(u):
                return Ticket.objects.filter(assigned_to=u).exclude(
                    status__in=["resolved", "closed"]).count()
            best = min(techs, key=load)
            suggested = {"id": best.id, "name": best.name, "open_tickets": load(best)}
        seconds = ticket.sla_seconds_remaining
        if ticket.status in ("resolved", "closed"):
            risk = "closed"
        elif seconds is not None and seconds < 0:
            risk = "overdue"
        elif seconds is not None and seconds < 4 * 3600:
            risk = "high"
        elif seconds is not None and seconds < 24 * 3600:
            risk = "medium"
        else:
            risk = "low"
        summary = (f"{category} ticket, suggested {priority} priority. "
                   f"Customer reports: {ticket.title}. "
                   f"Status {ticket.status.replace('_', ' ')}, SLA risk {risk}.")
        source = "keyword"
        if request.query_params.get("ai") == "1":
            try:
                from ai_assistant.ollama_client import ollama_generate, ollama_status
                if ollama_status().get("model_available"):
                    text = ollama_generate(
                        "Summarise this IT support ticket in 2 short sentences for a technician. "
                        f"Title: {ticket.title}\nDescription: {ticket.description[:1200]}")
                    if text:
                        summary, source = text, "phi3"
            except Exception:
                pass
        return Response({
            "summary": summary, "summary_source": source,
            "suggested_category": category, "suggested_priority": priority,
            "suggested_assignee": suggested, "sla_risk": risk,
            "sla_label": ticket.sla_label, "is_overdue": ticket.is_overdue,
        })

    @action(detail=False, methods=["get"], url_path="export-csv")
    def export_csv(self, request):
        """Staff/admin CSV export of tickets visible to the requester."""
        if request.user.role not in ("admin", "technician"):
            return Response({"detail": "Staff only."},
                            status=status.HTTP_403_FORBIDDEN)
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="tickets.csv"'
        writer = csv.writer(response)
        writer.writerow(["id", "title", "customer", "status", "priority",
                         "category", "assigned_to", "sla_due_at", "created_at",
                         "rating"])
        for t in self.filter_queryset(self.get_queryset())[:1000]:
            rating = getattr(t, "rating", None)
            writer.writerow([t.pk, t.title, t.user.name, t.status, t.priority,
                             t.auto_category,
                             t.assigned_to.name if t.assigned_to else "",
                             t.sla_due_at.isoformat() if t.sla_due_at else "",
                             t.created_at.isoformat(),
                             rating.score if rating else ""])
        return response

    @action(detail=True, methods=["get", "post"],
            parser_classes=[MultiPartParser, FormParser])
    def attachments(self, request, pk=None):
        """List attachments, or upload one (multipart field "file").

        Owner/staff only: get_object() uses the role-scoped queryset, so a
        ticket belonging to someone else is a 404 for a normal user.
        """
        ticket = self.get_object()
        if request.method == "GET":
            rows = ticket.attachments.select_related("uploaded_by").all()
            return Response(TicketAttachmentSerializer(
                rows, many=True, context={"request": request}).data)
        upload = request.FILES.get("file")
        if not upload:
            return Response({"detail": "Attach a file in the 'file' field."},
                            status=status.HTTP_400_BAD_REQUEST)
        ext = os.path.splitext(upload.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            return Response(
                {"detail": "Only images (jpg, png, gif, webp), PDF or TXT "
                           "files are allowed."},
                status=status.HTTP_400_BAD_REQUEST)
        if upload.size > MAX_ATTACHMENT_BYTES:
            return Response({"detail": "File is too large (max 5 MB)."},
                            status=status.HTTP_400_BAD_REQUEST)
        attachment = TicketAttachment.objects.create(
            ticket=ticket, uploaded_by=request.user, file=upload,
            original_name=upload.name, size=upload.size,
            content_type=getattr(upload, "content_type", "") or "")
        log_audit(request.user, "ticket.attachment", "Ticket", ticket.pk,
                  upload.name)
        return Response(TicketAttachmentSerializer(
            attachment, context={"request": request}).data,
            status=status.HTTP_201_CREATED)
