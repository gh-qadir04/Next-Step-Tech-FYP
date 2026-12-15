"""Create SLA-overdue notifications for all overdue tickets (v2.1).

Run manually or from a scheduler, e.g. daily:
    python manage.py check_overdue_tickets
Deduped: at most one unread overdue notification per ticket per day
per recipient (owner + assignee). No Celery/Redis needed.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from tickets.models import Ticket
from tickets.overdue import notify_overdue_for


class Command(BaseCommand):
    help = "Create deduped SLA-overdue notifications for overdue tickets."

    def handle(self, *args, **options):
        overdue = Ticket.objects.filter(
            sla_due_at__lt=timezone.now()).exclude(
            status__in=["resolved", "closed"]).select_related("user", "assigned_to")
        created = notify_overdue_for(overdue)
        self.stdout.write(self.style.SUCCESS(
            f"{overdue.count()} overdue ticket(s); {created} notification(s) created."))
