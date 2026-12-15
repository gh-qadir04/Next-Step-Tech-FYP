"""Backfill knowledge-base embeddings via Ollama (v4, optional).

Run after: ollama pull nomic-embed-text
Safe to re-run; without the model it reports and changes nothing."""
from django.conf import settings
from django.core.management.base import BaseCommand

from ai_assistant.ollama_client import ollama_embed
from knowledgebase.models import KnowledgeArticle


class Command(BaseCommand):
    help = "Embed knowledge-base articles for semantic AI search"

    def handle(self, *args, **options):
        done = failed = 0
        for art in KnowledgeArticle.objects.all():
            vec = ollama_embed(f"{art.title}\n{art.tags}\n{art.body}")
            if vec:
                art.embedding = vec
                art.save(update_fields=["embedding"])
                done += 1
            else:
                failed += 1
        self.stdout.write(
            f"Embedded {done} article(s), {failed} failed "
            f"(model {settings.OLLAMA_EMBED_MODEL}).")
        if failed and not done:
            self.stdout.write(
                f"Embedding model unavailable. Run: ollama pull "
                f"{settings.OLLAMA_EMBED_MODEL} — keyword search still works.")
