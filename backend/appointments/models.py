"""Appointment booking (UC-4). A consultant cannot be double-booked."""
from django.conf import settings
from django.db import models

TIME_SLOTS = [
    ("09:00", "09:00 – 10:00"),
    ("10:00", "10:00 – 11:00"),
    ("11:00", "11:00 – 12:00"),
    ("13:00", "13:00 – 14:00"),
    ("14:00", "14:00 – 15:00"),
    ("15:00", "15:00 – 16:00"),
    ("16:00", "16:00 – 17:00"),
]

CONSULTANTS = [
    ("Ahmed Raza", "Ahmed Raza"),
    ("Ayesha Khan", "Ayesha Khan"),
    ("Bilal Ahmed", "Bilal Ahmed"),
    ("Sara Malik", "Sara Malik"),
]


class Appointment(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("confirmed", "Confirmed"),
        ("cancelled", "Cancelled"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="appointments")
    consultant = models.CharField(max_length=100, choices=CONSULTANTS)
    service = models.ForeignKey("services.Service", on_delete=models.SET_NULL,
                                null=True, blank=True, related_name="appointments")
    date = models.DateField()
    time_slot = models.CharField(max_length=5, choices=TIME_SLOTS)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # A consultant can hold only one ACTIVE appointment per date+slot;
        # a cancelled slot can be booked again (v3 conditional constraint).
        constraints = [models.UniqueConstraint(
            fields=["consultant", "date", "time_slot"],
            condition=~models.Q(status="cancelled"),
            name="unique_active_appointment_slot")]
        ordering = ["-date", "time_slot"]

    def __str__(self):
        return f"{self.consultant} — {self.date} {self.time_slot} ({self.status})"
