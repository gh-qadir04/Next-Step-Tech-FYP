"""WebSocket live chat (v4): presence, typing, read ticks.

ws/chat/<room_id>/?token=<JWT access token>
Client events: {"type":"message","text":...} {"type":"typing"} {"type":"read"}
Server events: message / presence / typing / read.
In-memory presence (single local server, no Redis needed)."""
import json
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken

PRESENCE = {}  # room_id -> {channel_name: {id, name, role}}


def serialize_message(m):
    return {"id": m.id, "room": m.room_id, "sender": m.sender_id,
            "sender_name": "System" if m.is_system or not m.sender else m.sender.name,
            "sender_role": "system" if m.is_system or not m.sender else m.sender.role,
            "is_system": m.is_system, "message": m.message,
            "created_at": m.created_at.isoformat(),
            "read_by": list(m.read_by.values_list("id", flat=True))}


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = int(self.scope["url_route"]["kwargs"]["room_id"])
        self.group = f"chat_{self.room_id}"
        qs = parse_qs(self.scope.get("query_string", b"").decode())
        token = (qs.get("token") or [""])[0]
        self.user = await self._auth(token)
        if not self.user or not await self._can_access():
            await self.close(code=4403)
            return
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        PRESENCE.setdefault(self.room_id, {})[self.channel_name] = {
            "id": self.user.id, "name": self.user.name, "role": self.user.role}
        await self._mark_read()
        await self._broadcast_presence()
        await self.channel_layer.group_send(self.group, {
            "type": "chat.read", "user_id": self.user.id})

    async def disconnect(self, code):
        room = PRESENCE.get(self.room_id, {})
        room.pop(self.channel_name, None)
        if hasattr(self, "group"):
            await self._broadcast_presence()
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data or "{}")
        except ValueError:
            return
        kind = data.get("type")
        if kind == "typing":
            await self.channel_layer.group_send(self.group, {
                "type": "chat.typing", "user_id": self.user.id,
                "name": self.user.name})
        elif kind == "read":
            await self._mark_read()
            await self.channel_layer.group_send(self.group, {
                "type": "chat.read", "user_id": self.user.id})
        elif kind == "message" and (data.get("text") or "").strip():
            messages = await self._save_message(data["text"].strip())
            for m in messages:
                await self.channel_layer.group_send(self.group, {
                    "type": "chat.message", "message": m})

    async def chat_message(self, event):
        await self.send(text_data=json.dumps(
            {"type": "message", "message": event["message"]}))

    async def chat_presence(self, event):
        await self.send(text_data=json.dumps(
            {"type": "presence", "users": event["users"],
             "staff_online": event["staff_online"]}))

    async def chat_typing(self, event):
        if event["user_id"] != self.user.id:
            await self.send(text_data=json.dumps(
                {"type": "typing", "user_id": event["user_id"],
                 "name": event["name"]}))

    async def chat_read(self, event):
        await self.send(text_data=json.dumps(
            {"type": "read", "user_id": event["user_id"]}))

    async def _broadcast_presence(self):
        users = list(PRESENCE.get(self.room_id, {}).values())
        await self.channel_layer.group_send(self.group, {
            "type": "chat.presence", "users": users,
            "staff_online": any(u["role"] in ("admin", "technician") for u in users)})

    @database_sync_to_async
    def _auth(self, token):
        try:
            user_id = AccessToken(token)["user_id"]
            return get_user_model().objects.get(pk=user_id, is_active=True)
        except Exception:
            return None

    @database_sync_to_async
    def _can_access(self):
        from .models import ChatRoom
        room = ChatRoom.objects.filter(pk=self.room_id).first()
        return bool(room) and (room.user_id == self.user.id or room.peer_id == self.user.id
                               or (room.peer_id is None and self.user.role in ("admin", "technician")))

    @database_sync_to_async
    def _mark_read(self):
        from .models import ChatMessage, ChatRoomRead
        ChatRoomRead.objects.update_or_create(
            room_id=self.room_id, user=self.user,
            defaults={"last_read_at": timezone.now()})
        for m in ChatMessage.objects.filter(room_id=self.room_id).exclude(sender=self.user):
            m.read_by.add(self.user)

    @database_sync_to_async
    def _save_message(self, text):
        from .models import ChatMessage, ChatRoom
        from .views import ensure_ack, notify_message
        room = ChatRoom.objects.get(pk=self.room_id)
        msg = ChatMessage.objects.create(room=room, sender=self.user, message=text)
        msg.read_by.add(self.user)
        notify_message(room, self.user, text)
        out = [serialize_message(msg)]
        if self.user.role == "user" and room.peer_id is None:
            ack = ensure_ack(room)
            if ack:
                out.append(serialize_message(ack))
        return out
