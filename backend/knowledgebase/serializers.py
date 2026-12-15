from rest_framework import serializers

from .models import KnowledgeArticle


class KnowledgeArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = KnowledgeArticle
        fields = ["id", "title", "body", "category", "tags", "created_at", "updated_at"]
        read_only_fields = ["created_at", "updated_at"]
