"""Helper: create an in-app notification + email copy (v4).

Email uses SMTP when configured in .env, console backend in development.
Fail-silent: an email problem must never break the main action. Users can
turn email copies off in Profile (email_notifications)."""
import re

from django.conf import settings
from core.emailing import send_email

from .models import Notification


def derive_link(message, type="general"):
    """Destination for a notification click (v49): exact item when the
    message names it (Ticket #id), else the relevant page. Used when a
    caller does not pass an explicit link, so no notification is a dead end."""
    m = re.search(r"[Tt]icket #(\d+)", message or "")
    if m:
        return f"/tickets/{m.group(1)}"
    msg = (message or "").lower()
    if "your post" in msg or "commented on" in msg:
        return "/community"
    if "connection" in msg or "endorsed" in msg or "recommendation" in msg:
        return "/network"
    if "applied for" in msg:
        return "/jobs"
    if "sent you a message" in msg:
        return "/chat"
    return {"ticket": "/tickets", "appointment": "/appointments",
            "payment": "/payments", "network": "/network", "job": "/jobs",
            "chat": "/chat", "marketplace": "/marketplace"}.get(type, "/dashboard")


def notify(user, message, type="general", email=True, link=""):
    note = Notification.objects.create(
        user=user, message=message, type=type,
        link=link or derive_link(message, type))
    try:
        if (email and getattr(settings, "EMAIL_NOTIFICATIONS", True)
                and getattr(user, "email_notifications", True) and user.email):
            send_email("Next Step Tech notification",
                       f"Hello {user.name},\n\n{message}\n\n"
                       "Open Next Step Tech to see details.",
                       user.email, fail_silently=True)
    except Exception:
        pass
    return note
