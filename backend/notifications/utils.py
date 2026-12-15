"""Helper: create an in-app notification + email copy (v4).

Email uses SMTP when configured in .env, console backend in development.
Fail-silent: an email problem must never break the main action. Users can
turn email copies off in Profile (email_notifications)."""
from django.conf import settings
from django.core.mail import send_mail

from .models import Notification


def notify(user, message, type="general", email=True):
    note = Notification.objects.create(user=user, message=message, type=type)
    try:
        if (email and getattr(settings, "EMAIL_NOTIFICATIONS", True)
                and getattr(user, "email_notifications", True) and user.email):
            send_mail("Next Step Tech notification",
                      f"Hello {user.name},\n\n{message}\n\n"
                      "Open Next Step Tech to see details.",
                      settings.DEFAULT_FROM_EMAIL, [user.email],
                      fail_silently=True)
    except Exception:
        pass
    return note
