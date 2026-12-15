"""Chat API (UC-6, v3): rooms + messages, polling, system acknowledgement,
per-user unread counts. WebSocket live (v4) with REST fallback, no fake human replies — the only
automatic message is a clearly labelled System acknowledgement."""
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import ChatMessage, ChatRoom, ChatRoomRead
from .serializers import ChatMessageSerializer, ChatRoomSerializer

ACK_TEXT = ("Thanks for your message. A technician will reply here soon. "
            "For instant help, try the AI Assistant.")


def ensure_ack(room):
    """Add one System acknowledgement while waiting for a staff reply."""
    msgs = list(room.messages.order_by("created_at"))
    last_staff_idx = -1
    for i, m in enumerate(msgs):
        if not m.is_system and m.sender and m.sender.role in ("admin", "technician"):
            last_staff_idx = i
    since_staff = msgs[last_staff_idx + 1:]
    if any(m.is_system for m in since_staff):
        return None
    return ChatMessage.objects.create(room=room, sender=None, is_system=True,
                                      message=ACK_TEXT)


def mark_read(room, user):
    ChatRoomRead.objects.update_or_create(
        room=room, user=user, defaults={"last_read_at": timezone.now()})
    for m in room.messages.exclude(sender=user):
        m.read_by.add(user)


def broadcast_message(room_id, message):
    """Push a REST-created message to WebSocket clients (v4, fail-silent)."""
    try:
        from asgiref.sync import async_to_sync
        from channels.layers import get_channel_layer
        from .consumers import serialize_message
        layer = get_channel_layer()
        if layer:
            async_to_sync(layer.group_send)(
                f"chat_{room_id}",
                {"type": "chat.message", "message": serialize_message(message)})
    except Exception:
        pass


class ChatRoomViewSet(viewsets.ModelViewSet):
    serializer_class = ChatRoomSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = ChatRoom.objects.select_related("user", "ticket") \
            .prefetch_related("messages", "messages__sender", "read_markers") \
            .order_by("-created_at")
        if user.role in ("admin", "technician"):
            return qs
        return qs.filter(user=user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        room = self.get_object()
        mark_read(room, request.user)
        return Response(self.get_serializer(room).data)

    @action(detail=False, methods=["post"])
    def general(self, request):
        """Get-or-create the user's general support room (+ System ack)."""
        room, created = ChatRoom.objects.get_or_create(
            user=request.user, ticket__isnull=True,
            defaults={"title": "General Support"})
        if created or not room.messages.exists():
            ensure_ack(room)
        room = self.get_queryset().get(pk=room.pk)
        mark_read(room, request.user)
        return Response(ChatRoomSerializer(
            room, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def send(self, request, pk=None):
        room = self.get_object()
        serializer = ChatMessageSerializer(
            data={**request.data, "room": room.pk})
        serializer.is_valid(raise_exception=True)
        message = serializer.save(room=room, sender=request.user)
        message.read_by.add(request.user)
        broadcast_message(room.pk, message)
        if request.user.role == "user":
            ack = ensure_ack(room)
            if ack:
                broadcast_message(room.pk, ack)
        mark_read(room, request.user)
        return Response(ChatMessageSerializer(message).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        room = self.get_object()
        mark_read(room, request.user)
        return Response({"detail": "Marked as read.", "unread_count": 0})


class ChatMessageViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ChatMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = ChatMessage.objects.select_related("sender", "room")
        room_id = self.request.query_params.get("room")
        if room_id:
            qs = qs.filter(room_id=room_id)
        if user.role not in ("admin", "technician"):
            qs = qs.filter(room__user=user)
        return qs.order_by("created_at")
