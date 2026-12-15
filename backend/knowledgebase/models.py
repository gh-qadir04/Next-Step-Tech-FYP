"""Knowledge base articles (UC-7): searchable help content."""
from django.db import models


class KnowledgeArticle(models.Model):
    title = models.CharField(max_length=200)
    body = models.TextField()
    category = models.CharField(max_length=50, default="General")
    tags = models.CharField(max_length=200, blank=True,
                            help_text="Comma-separated tags")
    embedding = models.JSONField(null=True, blank=True,
                                 help_text="Vector from Ollama embed model (v4)")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
