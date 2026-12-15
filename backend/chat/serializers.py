from rest_framework import serializers

from .models import ChatMessage, ChatRoom


class ChatMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()
    sender_role = serializers.SerializerMethodField()
    read_by = serializers.PrimaryKeyRelatedField(many=True, read_only=True)

    class Meta:
        model = ChatMessage
        fields = ["id", "room", "sender", "sender_name", "sender_role",
                  "is_system", "message", "created_at", "read_by"]
        read_only_fields = ["sender", "is_system"]

    def get_sender_name(self, obj):
        return "System" if obj.is_system or not obj.sender else obj.sender.name

    def get_sender_role(self, obj):
        return "system" if obj.is_system or not obj.sender else obj.sender.role


class ChatRoomSerializer(serializers.ModelSerializer):
    messages = ChatMessageSerializer(many=True, read_only=True)
    user_name = serializers.CharField(source="user.name", read_only=True)
    customer_name = serializers.CharField(source="user.name", read_only=True)
    unread_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    last_message_at = serializers.SerializerMethodField()

    class Meta:
        model = ChatRoom
        fields = ["id", "user", "user_name", "customer_name", "ticket", "title",
                  "messages", "unread_count", "last_message",
                  "last_message_at", "created_at"]
        read_only_fields = ["user"]

    def _last(self, obj):
        msgs = list(obj.messages.all())
        return msgs[-1] if msgs else None

    def get_last_message(self, obj):
        last = self._last(obj)
        return last.message[:120] if last else ""

    def get_last_message_at(self, obj):
        last = self._last(obj)
        return last.created_at.isoformat() if last else None

    def get_unread_count(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return 0
        user = request.user
        marker = obj.read_markers.filter(user=user).first()
        qs = obj.messages.all()
        if marker:
            qs = qs.filter(created_at__gt=marker.last_read_at)
        # Staff: unread customer messages. Customer: unread staff/system.
        if user.role in ("admin", "technician"):
            qs = qs.filter(is_system=False).exclude(sender=user)
            qs = qs.filter(sender__role="user")
        else:
            qs = qs.exclude(sender=user)
        return qs.count()
