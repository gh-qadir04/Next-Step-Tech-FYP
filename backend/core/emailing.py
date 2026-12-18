"""Outbound email (v20).

Render free web services block outbound SMTP ports 25/465/587, so Gmail
SMTP cannot send from the deployed backend. When BREVO_API_KEY is set,
email goes through Brevo's HTTPS API (port 443, free tier, verified
sender email - no domain needed). Without it, Django's configured
EMAIL_BACKEND is used (console locally, SMTP where allowed).
"""
import json
import urllib.request

from django.conf import settings
from django.core.mail import send_mail


def send_email(subject, body, recipient, fail_silently=False):
    """Send one plain-text email. Raises on failure unless fail_silently."""
    api_key = getattr(settings, "BREVO_API_KEY", "")
    if api_key:
        sender_email = (getattr(settings, "BREVO_SENDER_EMAIL", "")
                        or settings.DEFAULT_FROM_EMAIL)
        payload = {
            "sender": {"email": sender_email,
                       "name": getattr(settings, "BREVO_SENDER_NAME",
                                       "Next Step Tech")},
            "to": [{"email": recipient}],
            "subject": subject,
            "textContent": body,
        }
        req = urllib.request.Request(
            "https://api.brevo.com/v3/smtp/email",
            data=json.dumps(payload).encode(),
            headers={"api-key": api_key,
                     "Content-Type": "application/json",
                     "Accept": "application/json"},
            method="POST")
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                resp.read()
        except Exception:
            if fail_silently:
                return 0
            raise
        return 1
    return send_mail(subject, body, settings.DEFAULT_FROM_EMAIL,
                     [recipient], fail_silently=fail_silently)
