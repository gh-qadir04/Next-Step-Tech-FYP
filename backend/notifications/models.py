"""In-app notifications (UC-10). Created automatically on ticket,
appointment and payment events (see notifications/utils.py)."""
from django.conf import settings
from django.db import models


class Notification(models.Model):
    TYPE_CHOICES = [
        ("ticket", "Ticket"),
        ("appointment", "Appointment"),
        ("payment", "Payment"),
        ("general", "General"),
        ("network", "Network"),
        ("job", "Job"),
        ("chat", "Chat"),
        ("marketplace", "Marketplace"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="notifications")
    message = models.CharField(max_length=300)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="general")
    link = models.CharField(max_length=300, blank=True)  # in-app page to open on click
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"To {self.user.name}: {self.message[:60]}"
