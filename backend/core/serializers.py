from rest_framework import serializers

from .models import AuditLog, ContactMessage, Review


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ["id", "name", "email", "subject", "message", "handled",
                  "created_at"]
        read_only_fields = ["handled"]


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.name", read_only=True)
    service_title = serializers.CharField(source="service.title", read_only=True)

    class Meta:
        model = Review
        fields = ["id", "user", "user_name", "service", "service_title",
                  "rating", "comment", "created_at"]
        read_only_fields = ["user"]

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return value

    def validate_comment(self, value):
        return (value or "").strip()[:1000]


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.name", read_only=True, default="")
    class Meta:
        model = AuditLog
        fields = ["id", "actor", "actor_name", "action", "entity", "entity_id", "detail", "created_at"]
