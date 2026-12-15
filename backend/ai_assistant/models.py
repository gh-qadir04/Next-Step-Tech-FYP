"""Saved AI Assistant chat history (v2.1), one row per question/answer."""
from django.conf import settings
from django.db import models


class AiChatHistory(models.Model):
    SOURCE_CHOICES = [("ollama-phi3", "Phi-3 via Ollama (knowledge base)"),
                      ("ollama-phi3-general", "Phi-3 general knowledge"),
                      ("fallback-kb", "Knowledge-base fallback"),
                      ("cloud-ai", "Cloud AI (knowledge base)"),
                      ("cloud-ai-general", "Cloud AI general knowledge"),
                      ("fallback-offline", "AI offline, no KB match")]
    MODE_CHOICES = [("kb", "Knowledge base"), ("general", "General knowledge")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="ai_chat_history")
    question = models.TextField()
    answer = models.TextField()
    source = models.CharField(max_length=30, choices=SOURCE_CHOICES,
                              default="fallback-kb")
    sources = models.JSONField(default=list, blank=True)
    mode = models.CharField(max_length=10, choices=MODE_CHOICES, default="kb")
    feedback = models.CharField(max_length=20, blank=True, choices=[
        ("helpful", "Helpful"), ("not_helpful", "Not helpful")])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "AI chat history"

    def __str__(self):
        return f"{self.user.name}: {self.question[:60]} ({self.source})"
