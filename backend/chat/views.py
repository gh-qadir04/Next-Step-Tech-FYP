"""Chat API (UC-6, v3): rooms + messages, polling, system acknowledgement,
per-user unread counts. WebSocket live (v4) with REST fallback, no fake human replies — the only
automatic message is a clearly labelled System acknowledgement."""
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import ChatMessage, ChatRoom, ChatRoomRead
from .serializers import ChatMessageSerializer, ChatRoomSerializer

def notify_message(room, sender, text):
    """In-app notification for direct messages / staff replies (v35)."""
    from notifications.utils import notify
    if room.peer_id:
        recipient = room.peer if sender.id == room.user_id else room.user
    elif sender.role in ("admin", "technician"):
        recipient = room.user
    else:
        return  # user -> support queue: staff see it in chat, no single recipient
    if recipient and recipient.id != sender.id:
        notify(recipient, f"{sender.name} sent you a message: {text[:80]}",
               "chat", email=False, link=f"/chat?room={room.pk}")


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
        # Participants see their rooms; staff see support rooms (peer null), not private DMs.
        cond = Q(user=user) | Q(peer=user)
        if user.role in ("admin", "technician"):
            cond |= Q(peer__isnull=True)
        return qs.filter(cond)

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
            user=request.user, ticket__isnull=True, peer__isnull=True,
            defaults={"title": "General Support"})
        if created or not room.messages.exists():
            ensure_ack(room)
        room = self.get_queryset().get(pk=room.pk)
        mark_read(room, request.user)
        return Response(ChatRoomSerializer(
            room, context={"request": request}).data)

    @action(detail=False, methods=["post"])
    def direct(self, request):
        """Get-or-create a 1-to-1 direct chat with another member (v32)."""
        other_id = request.data.get("user_id")
        other = get_user_model().objects.filter(pk=other_id).first()
        if not other:
            return Response({"detail": "User not found."}, status=404)
        if other == request.user:
            return Response({"detail": "Cannot message yourself."}, status=400)
        room = ChatRoom.objects.filter(
            Q(user=request.user, peer=other) | Q(user=other, peer=request.user)).first()
        if not room:
            room = ChatRoom.objects.create(
                user=request.user, peer=other,
                title=f"{request.user.name} & {other.name}")
        room = self.get_queryset().get(pk=room.pk)
        mark_read(room, request.user)
        return Response(ChatRoomSerializer(room, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def send(self, request, pk=None):
        room = self.get_object()
        serializer = ChatMessageSerializer(
            data={**request.data, "room": room.pk})
        serializer.is_valid(raise_exception=True)
        message = serializer.save(room=room, sender=request.user)
        message.read_by.add(request.user)
        broadcast_message(room.pk, message)
        notify_message(room, request.user, message.message)
        if request.user.role == "user" and room.peer_id is None:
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
        cond = Q(room__user=user) | Q(room__peer=user)
        if user.role in ("admin", "technician"):
            cond |= Q(room__peer__isnull=True)
        qs = qs.filter(cond)
        return qs.order_by("created_at")
