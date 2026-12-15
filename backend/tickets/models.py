"""Support tickets (UC-5) with comments, keyword auto-classification and SLA (v2)."""
from datetime import timedelta

from django.utils import timezone
from django.conf import settings
from django.db import models

from .classifier import classify_ticket

STATUSES = [
    ("open", "Open"),
    ("in_progress", "In Progress"),
    ("resolved", "Resolved"),
    ("closed", "Closed"),
]

PRIORITIES = [
    ("low", "Low"),
    ("medium", "Medium"),
    ("high", "High"),
    ("critical", "Critical"),
]


class Ticket(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="tickets")
    service = models.ForeignKey("services.Service", on_delete=models.SET_NULL,
                                null=True, blank=True, related_name="tickets")
    title = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUSES, default="open")
    priority = models.CharField(max_length=20, choices=PRIORITIES, default="medium")
    # Filled automatically by the keyword classifier at creation time.
    auto_category = models.CharField(max_length=50, default="Support")
    auto_priority = models.CharField(max_length=20, default="medium")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="assigned_tickets")
    sla_due_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    SLA_HOURS = {"critical": 4, "high": 8, "medium": 24, "low": 72}

    @property
    def sla_seconds_remaining(self):
        if not self.sla_due_at or self.status in ("resolved", "closed"):
            return None
        return int((self.sla_due_at - timezone.now()).total_seconds())

    @property
    def sla_label(self):
        """Human SLA countdown, e.g. 'due in 3h 20m' / 'overdue by 2d 1h'."""
        seconds = self.sla_seconds_remaining
        if seconds is None:
            return ""
        overdue = seconds < 0
        seconds = abs(seconds)
        days, rem = divmod(seconds, 86400)
        hours, rem = divmod(rem, 3600)
        minutes = rem // 60
        if days:
            span = f"{days}d {hours}h"
        elif hours:
            span = f"{hours}h {minutes}m"
        else:
            span = f"{max(minutes, 1)}m"
        return f"overdue by {span}" if overdue else f"due in {span}"

    @property
    def is_overdue(self):
        return bool(self.sla_due_at and self.status not in ("resolved", "closed")
                    and timezone.now() > self.sla_due_at)

    def save(self, *args, **kwargs):
        if not self.pk:  # classify + SLA only on creation
            self.auto_category, self.auto_priority = classify_ticket(
                self.title, self.description)
            if not self.sla_due_at:
                hours = self.SLA_HOURS.get(self.priority, 24)
                self.sla_due_at = timezone.now() + timedelta(hours=hours)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Ticket #{self.pk} — {self.title} ({self.status})"


class TicketComment(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE,
                               related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Comment on Ticket #{self.ticket_id} by {self.author.name}"


def _attachment_path(instance, filename):
    return f"ticket_attachments/{instance.ticket_id}/{filename}"


class TicketAttachment(models.Model):
    """File/image attached to a ticket (v2.1). Images, PDF or text, max 5 MB
    (validated in the upload endpoint)."""
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE,
                               related_name="attachments")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL,
                                    on_delete=models.CASCADE,
                                    related_name="ticket_attachments")
    file = models.FileField(upload_to=_attachment_path)
    original_name = models.CharField(max_length=255)
    size = models.PositiveIntegerField(default=0)
    content_type = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.original_name} on Ticket #{self.ticket_id}"

class TicketRating(models.Model):
    """Customer satisfaction rating after resolution (v3), one per ticket."""
    ticket = models.OneToOneField(Ticket, on_delete=models.CASCADE, related_name="rating")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="ticket_ratings")
    score = models.IntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class InternalNote(models.Model):
    """Staff-only note on a ticket (v3). Never shown to customers."""
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE,
                               related_name="internal_notes")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
