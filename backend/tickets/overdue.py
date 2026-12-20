"""SLA overdue notifications (v2.1) — no Celery/Redis.

Called when the ticket list/detail is fetched and from the
`check_overdue_tickets` management command. Creates at most ONE unread
overdue notification per ticket per day for the ticket owner and the
assigned technician, so repeated page loads never spam notifications.
"""
from django.utils import timezone

from notifications.models import Notification


def notify_overdue(ticket):
    """Create today's overdue notification(s) for one ticket. Returns count."""
    if not ticket.is_overdue:
        return 0
    today = timezone.localdate()
    created = 0
    recipients = {ticket.user}
    if ticket.assigned_to:
        recipients.add(ticket.assigned_to)
    for user in recipients:
        prefix = f"SLA overdue: Ticket #{ticket.pk} "
        exists = Notification.objects.filter(
            user=user, type="ticket", is_read=False,
            message__startswith=prefix, created_at__date=today).exists()
        if not exists:
            Notification.objects.create(
                user=user, type="ticket",
                message=(f"{prefix}'{ticket.title}' passed its SLA due time "
                         f"({ticket.sla_due_at:%Y-%m-%d %H:%M})."),
                link=f"/tickets/{ticket.pk}")
            created += 1
    return created


def notify_overdue_for(tickets):
    return sum(notify_overdue(t) for t in tickets)
