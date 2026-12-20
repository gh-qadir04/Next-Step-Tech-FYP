"""In-app chat support (UC-6, v4): WebSocket live chat with presence,
typing and read ticks; REST send/list retained as fallback."""
from django.conf import settings
from django.db import models


class ChatRoom(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="chat_rooms")
    peer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             null=True, blank=True, related_name="direct_chat_rooms",
                             help_text="Second participant for member-to-member direct chat (v32); null = support room")
    ticket = models.ForeignKey("tickets.Ticket", on_delete=models.SET_NULL,
                               null=True, blank=True, related_name="chat_rooms")
    title = models.CharField(max_length=200, default="Support Chat")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Room #{self.pk} — {self.title} ({self.user.name})"


class ChatMessage(models.Model):
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE,
                             related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                               null=True, blank=True)
    is_system = models.BooleanField(default=False)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    read_by = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True,
                                     related_name="read_chat_messages")

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        who = "System" if self.is_system or not self.sender else self.sender.name
        return f"{who}: {self.message[:50]}"

class ChatRoomRead(models.Model):
    """Per-user read marker for unread counts (v3)."""
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name="read_markers")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="chat_read_markers")
    last_read_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("room", "user")
