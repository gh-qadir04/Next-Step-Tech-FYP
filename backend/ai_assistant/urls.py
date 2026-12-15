from django.urls import path
from .views import ai_chat, ai_chat_stream, ai_feedback, ai_history, ai_status, ticket_suggest
urlpatterns = [
    path("status/", ai_status, name="ai-status"),
    path("chat/", ai_chat, name="ai-chat"),
    path("chat/stream/", ai_chat_stream, name="ai-chat-stream"),
    path("history/", ai_history, name="ai-history"),
    path("ticket-suggest/", ticket_suggest, name="ai-ticket-suggest"),
    path("history/<int:history_id>/feedback/", ai_feedback, name="ai-feedback"),
]
