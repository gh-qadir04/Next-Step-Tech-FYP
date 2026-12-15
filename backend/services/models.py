"""Service catalog (UC-2) and service requests (UC-3)."""
from django.conf import settings
from django.db import models

CATEGORIES = [
    ("IT Consulting", "IT Consulting"),
    ("Network", "Network"),
    ("Cloud", "Cloud"),
    ("Security", "Security"),
    ("Support", "Support"),
]

PRIORITIES = [
    ("low", "Low"),
    ("medium", "Medium"),
    ("high", "High"),
    ("critical", "Critical"),
]


class Service(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=50, choices=CATEGORIES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.category}) — Rs {self.price}"


class ServiceRequest(models.Model):
    """A client asks for a service to be delivered (UC-3)."""
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("rejected", "Rejected"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="service_requests")
    service = models.ForeignKey(Service, on_delete=models.CASCADE,
                                related_name="requests")
    description = models.TextField(help_text="What the client needs, in their words")
    priority = models.CharField(max_length=20, choices=PRIORITIES, default="medium")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Request #{self.pk} — {self.service.title} ({self.status})"


class Proposal(models.Model):
    """Marketplace proposal (v2): a technician bids on an open service request."""
    STATUS_CHOICES = [("pending", "Pending"), ("accepted", "Accepted"), ("rejected", "Rejected")]
    service_request = models.ForeignKey(ServiceRequest, on_delete=models.CASCADE, related_name="proposals")
    technician = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="proposals")
    price = models.DecimalField(max_digits=10, decimal_places=2)
    estimated_days = models.PositiveIntegerField(default=1)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("service_request", "technician")

    def __str__(self):
        return f"Proposal #{self.pk} by {self.technician.name} (${self.price}, {self.status})"


class SavedService(models.Model):
    """A service a user saved/favourited (v7)."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="saved_services")
    service = models.ForeignKey(Service, on_delete=models.CASCADE,
                                related_name="saved_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("user", "service")

    def __str__(self):
        return f"{self.user.name} saved {self.service.title}"
