"""Payments (UC-11): manual NayaPay transfer verified by an admin
(no automatic gateway). Historical card-method rows remain readable.
"""
import uuid

from django.conf import settings
from django.db import models


class Payment(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("pending_verification", "Pending verification"),
        ("completed", "Completed"),
        ("rejected", "Rejected"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
    ]
    METHOD_CHOICES = [
        ("demo_card", "Card (historical)"),
        ("demo", "Card (historical)"),
        ("nayapay_manual", "NayaPay (manual)"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="payments")
    service = models.ForeignKey("services.Service", on_delete=models.SET_NULL,
                                null=True, blank=True, related_name="payments")
    ticket = models.ForeignKey("tickets.Ticket", on_delete=models.SET_NULL,
                               null=True, blank=True, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, default="nayapay_manual")
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default="pending")
    reference = models.CharField(max_length=40, unique=True, editable=False)
    payment_date = models.DateTimeField(auto_now_add=True)
    # Manual NayaPay verification fields.
    transaction_id = models.CharField(max_length=80, unique=True, null=True, blank=True)
    proof = models.FileField(upload_to="payment_proofs/", null=True, blank=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name="verified_payments")
    verified_at = models.DateTimeField(null=True, blank=True)
    admin_note = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = ("NP-" if self.method == "nayapay_manual" else "DEMO-") + uuid.uuid4().hex[:12].upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Payment {self.reference} — Rs {self.amount} ({self.status})"
