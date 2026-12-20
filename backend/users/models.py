"""Custom user model (UC-1: registration / login).

Roles: user (client), technician (support staff), admin (platform admin).
Email is the unique login identifier.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_USER = "user"
    ROLE_TECHNICIAN = "technician"
    ROLE_ADMIN = "admin"
    ROLE_CHOICES = [
        (ROLE_USER, "User"),
        (ROLE_TECHNICIAN, "Technician"),
        (ROLE_ADMIN, "Admin"),
    ]

    name = models.CharField(max_length=150, help_text="Full name")
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_USER)
    phone = models.CharField(max_length=30, blank=True)
    email_notifications = models.BooleanField(default=True)
    # v4.1 profile: avatar image (FileField avoids a Pillow dependency;
    # type/size are validated in the serializer), company/address/bio.
    avatar = models.FileField(upload_to="avatars/", blank=True, null=True)
    # Avatar bytes as data URI in DB so profile picture survives
    # Render free redeploys (temporary disk). Max 2 MB validated.
    avatar_data = models.TextField(blank=True)
    company = models.CharField(max_length=150, blank=True)
    address = models.CharField(max_length=255, blank=True)
    bio = models.TextField(blank=True)
    last_seen = models.DateTimeField(null=True, blank=True)  # v53 online presence

    # Keep username for Django admin compatibility, but login uses email.
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "name"]

    def __str__(self):
        return f"{self.name} <{self.email}> ({self.role})"

    @property
    def is_staff_user(self):
        return self.role in (self.ROLE_ADMIN, self.ROLE_TECHNICIAN)


class EmailLoginCode(models.Model):
    """One-time 6-digit Gmail login code (v19). Only the hash is stored."""
    email = models.EmailField(db_index=True)
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
