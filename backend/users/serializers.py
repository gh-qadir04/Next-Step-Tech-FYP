from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class RegisterSerializer(serializers.ModelSerializer):
    """UC-1: registration. Password must be at least 8 characters."""

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "name", "username", "email", "password", "role"]
        extra_kwargs = {"role": {"read_only": True}}  # nobody self-registers as admin

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


AVATAR_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}
AVATAR_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
AVATAR_MAX_BYTES = 2 * 1024 * 1024


class UserSerializer(serializers.ModelSerializer):
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "name", "username", "email", "role", "phone",
                  "email_notifications", "avatar", "avatar_url", "company",
                  "address", "bio", "date_joined"]
        read_only_fields = ["id", "role", "date_joined", "email", "username",
                            "avatar_url"]
        extra_kwargs = {"avatar": {"write_only": True, "required": False}}

    def get_avatar_url(self, obj):
        if getattr(obj, "avatar_data", ""):
            return obj.avatar_data
        if not obj.avatar:
            return None
        request = self.context.get("request")
        url = request.build_absolute_uri(obj.avatar.url) if request else obj.avatar.url
        # Render proxy reports http; https pages block http images (mixed content).
        return url.replace("http://", "https://", 1) if url.startswith("http://") and "onrender.com" in url else url

    def validate_avatar(self, value):
        if value is None:
            return value
        import os
        ext = os.path.splitext(value.name or "")[1].lower()
        if ext not in AVATAR_EXTS or getattr(value, "content_type", "") not in AVATAR_TYPES:
            raise serializers.ValidationError(
                "Avatar must be a PNG, JPG, GIF or WebP image.")
        if value.size > AVATAR_MAX_BYTES:
            raise serializers.ValidationError("Avatar must be 2 MB or smaller.")
        return value

    def validate_bio(self, value):
        return (value or "").strip()[:1000]


class AdminUserSerializer(serializers.ModelSerializer):
    """Admin view of a user (role can be changed by an admin)."""

    class Meta:
        model = User
        fields = ["id", "name", "username", "email", "role", "phone",
                  "email_notifications", "company", "address", "bio",
                  "date_joined", "is_active"]
