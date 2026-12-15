from rest_framework import serializers

from .models import InternalNote, Ticket, TicketAttachment, TicketComment, TicketRating


class TicketCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.name", read_only=True)

    class Meta:
        model = TicketComment
        fields = ["id", "ticket", "author", "author_name", "body", "created_at"]
        read_only_fields = ["author"]


class TicketAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.name", read_only=True)
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = TicketAttachment
        fields = ["id", "ticket", "uploaded_by", "uploaded_by_name", "file",
                  "file_url", "original_name", "size", "content_type", "created_at"]
        read_only_fields = fields

    def get_file_url(self, obj):
        if not obj.file:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.file.url) if request else obj.file.url


class TicketSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.name", read_only=True)
    service_title = serializers.CharField(source="service.title", read_only=True)
    assigned_name = serializers.CharField(source="assigned_to.name", read_only=True)
    comments = TicketCommentSerializer(many=True, read_only=True)
    rating = serializers.SerializerMethodField()
    internal_notes = serializers.SerializerMethodField()
    attachments = TicketAttachmentSerializer(many=True, read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)
    sla_label = serializers.CharField(read_only=True)
    sla_seconds_remaining = serializers.IntegerField(read_only=True)

    def get_rating(self, obj):
        rating = getattr(obj, "rating", None)
        return TicketRatingSerializer(rating).data if rating else None

    def get_internal_notes(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return []
        if request.user.role not in ("admin", "technician"):
            return []
        return InternalNoteSerializer(obj.internal_notes.all(), many=True).data

    class Meta:
        model = Ticket
        fields = ["id", "user", "user_name", "service", "service_title", "title",
                  "description", "status", "priority", "auto_category",
                  "auto_priority", "assigned_to", "assigned_name", "comments",
                  "attachments", "rating", "internal_notes", "sla_due_at", "is_overdue", "sla_label",
                  "sla_seconds_remaining", "created_at", "resolved_at"]
        read_only_fields = ["user", "auto_category", "auto_priority", "resolved_at", "sla_due_at"]

class TicketRatingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketRating
        fields = ["id", "ticket", "user", "score", "comment", "created_at", "updated_at"]
        read_only_fields = ["ticket", "user", "created_at", "updated_at"]


class InternalNoteSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.name", read_only=True)

    class Meta:
        model = InternalNote
        fields = ["id", "ticket", "author", "author_name", "body", "created_at"]
        read_only_fields = ["ticket", "author", "created_at"]
