"""AI Assistant API (v2.1): Ollama Phi-3 with honest offline fallback.

- GET    /api/ai/status/          Ollama reachable? Phi-3 pulled?
- POST   /api/ai/chat/            structured answer; saved to user history
- GET    /api/ai/history/         current user's saved AI chats
- DELETE /api/ai/history/         clear current user's saved AI chats
- POST   /api/ai/ticket-suggest/  category/priority/steps via Phi-3, else classifier

v2.1 changes: structured answers (likely cause / numbered checks / when to
open a ticket), relevance-filtered KB sources (a Wi-Fi question must not
cite an unrelated phishing article), and per-user saved history.

No endpoint returns 500 when Ollama is absent. The `source` field always
says honestly where the answer came from: "ollama-phi3" or "fallback-kb"
(ticket-suggest fallback source is "fallback-classifier").
"""
import json
import math
import re

from django.db.models import Q
from rest_framework import permissions
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.response import Response

from knowledgebase.models import KnowledgeArticle
from tickets.classifier import classify_ticket

from .models import AiChatHistory
from . import ollama_client
from .ollama_client import cloud_generate, ollama_embed, ollama_generate, ollama_generate_stream, ollama_status

STOPWORDS = {"the", "a", "an", "is", "are", "my", "i", "to", "of", "and", "or",
             "how", "what", "why", "when", "can", "do", "does", "in", "on",
             "for", "with", "it", "this", "that", "me", "we", "you", "please",
             "should", "check", "first", "help", "problem", "issue", "get",
             "getting", "keep", "keeps", "not", "no", "yes", "if", "so"}


def _tokens(text):
    """Meaningful lowercase tokens; 'Wi-Fi' normalises to 'wifi'."""
    text = (text or "").lower().replace("wi-fi", "wifi").replace("wi fi", "wifi")
    return [w for w in re.findall(r"[a-z0-9]+", text)
            if w not in STOPWORDS and len(w) > 2]


def search_kb_keyword(question, limit=3):
    """Relevance-filtered keyword KB search (fallback).

    A title hit weighs 3, a tag hit 2, a body hit 1 (per distinct question
    word). An article is cited only if it matches at least two distinct
    question words (or one strong title/tag word) AND scores at least 40%
    of the best article. That keeps tangential one-word overlaps — e.g.
    the phishing article for a Wi-Fi question — out of the sources.
    """
    words = set(_tokens(question))
    if not words:
        return []
    query = Q()
    for w in words:
        query |= Q(title__icontains=w) | Q(body__icontains=w) | Q(tags__icontains=w)
    scored = []
    for art in KnowledgeArticle.objects.filter(query).distinct():
        title_words = set(_tokens(art.title))
        tag_words = set(_tokens(art.tags))
        body_words = set(_tokens(art.body))
        matched = words & (title_words | tag_words | body_words)
        score = (3 * len(words & title_words) + 2 * len(words & tag_words)
                 + len(words & body_words))
        if score:
            scored.append((score, len(matched), art))
    if not scored:
        return []
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    top = scored[0][0]
    relevant = [(art, round(100 * score / top)) for score, matched, art in scored
                if score >= 0.4 * top and (matched >= 2 or score >= 3)]
    return relevant[:limit]


def _cosine(a, b):
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def search_kb_scored(question, limit=3):
    """Return ([(article, relevance_pct)], method) — semantic embeddings
    when available, honest keyword fallback otherwise (v4)."""
    embedded = [a for a in KnowledgeArticle.objects.exclude(embedding__isnull=True)
                if a.embedding]
    if embedded:
        qvec = ollama_embed(question)
        if qvec:
            ranked = sorted((( _cosine(qvec, a.embedding), a) for a in embedded),
                            key=lambda t: t[0], reverse=True)
            ranked = [(a, round(100 * max(score, 0))) for score, a in ranked
                      if score >= 0.35][:limit]
            if ranked:
                return ranked, "semantic"
    return search_kb_keyword(question, limit), "keyword"


def search_kb(question, limit=3):
    return [art for art, _pct in search_kb_scored(question, limit)[0]]


def _offline_fallback():
    """Honest answer when Ollama is absent and no KB article matches (v4.1).
    Never invents a general-knowledge answer without the model."""
    return ("AI offline\n"
            "The local Phi-3 model (Ollama) is not available right now, and "
            "this question does not match a knowledge-base article, so I "
            "cannot answer it honestly.\n\n"
            "What you can do\n"
            "1. Start Ollama and ask again for a general answer.\n"
            "2. Search the Knowledge Base page.\n"
            "3. Open a support ticket and our team will help.")


def _structured_fallback(articles):
    """Structured answer built from the best KB article (no Ollama needed)."""
    if not articles:
        return _offline_fallback()
    best = articles[0]
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", best.body) if s.strip()]
    checks = sentences[:4] or [best.body]
    numbered = "\n".join(f"{i}. {s}" for i, s in enumerate(checks, 1))
    return (f"Likely cause\n"
            f"Based on our knowledge-base article '{best.title}', this is a "
            f"known issue with a standard fix.\n\n"
            f"Checks to try\n{numbered}\n\n"
            f"When to open a ticket\n"
            f"If the checks above do not fix it, open a support ticket and "
            f"mention what you already tried.")


class AiThrottle(ScopedRateThrottle):
    scope = "ai"


def _save_and_respond(request, question, answer, source, titles,
                      sources_detail=None, search_method="keyword", mode="kb"):
    entry = AiChatHistory.objects.create(
        user=request.user, question=question, answer=answer,
        source=source, sources=titles, mode=mode)
    return Response({"answer": answer, "source": source, "mode": mode,
                     "articles": titles,
                     "sources_detail": sources_detail or [],
                     "search_method": search_method,
                     "history_id": entry.pk})


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def ai_status(request):
    from django.conf import settings
    data = ollama_status()
    data["cloud_configured"] = bool(getattr(settings, "GEMINI_API_KEY", ""))
    data["cloud_model"] = getattr(settings, "GEMINI_MODEL", "")
    data["cloud_last_error"] = ollama_client.CLOUD_LAST_ERROR
    return Response(data)


def _build_prompt(question, articles):
    context = "\n\n".join(f"[{a.title}]\n{a.body}" for a in articles) or "(no matching articles)"
    prompt = (
        "You are the Next Step Tech support assistant. Answer the user's "
        "question using ONLY the knowledge-base context below. If the context "
        "does not answer it, say you are not sure under Likely cause and "
        "suggest opening a support ticket. Use EXACTLY these three headings, "
        "in this order, and nothing before the first heading:\n"
        "Likely cause\n"
        "Checks to try\n"
        "When to open a ticket\n"
        "Under Checks to try give a numbered list of 3 to 5 short, practical "
        "steps. Keep the whole answer under 180 words.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}\n\nAnswer:")
    return prompt


PROBLEM_WORDS = {"slow", "broken", "error", "fails", "failing", "failed",
                 "disconnect", "disconnects", "dropping", "drops", "down",
                 "crash", "crashes", "stuck", "blank", "cant", "wont"}


def _build_general_prompt(question):
    """General-knowledge prompt (v4.1): Phi-3 may use its own knowledge,
    honestly labelled by the caller as not from the knowledge base."""
    words = set(re.findall(r"[a-z]+", question.lower()))
    if words & PROBLEM_WORDS:
        headings = ("Likely cause\nChecks to try\nWhen to open a ticket\n"
                    "Under Checks to try give a numbered list of 3 to 5 "
                    "short, practical steps.")
    else:
        headings = ("Short answer\nKey points\nExample\n"
                    "Under Key points give a numbered list of 3 to 5 short "
                    "points. Under Example give one simple real-life example.")
    return (
        "You are the Next Step Tech assistant. Answer the user's question "
        "from your general knowledge. This answer is NOT from a knowledge "
        "base, so do not claim it is. Use EXACTLY these three headings, in "
        "this order, and nothing before the first heading:\n"
        f"{headings}\n"
        "Keep the whole answer under 200 words. Be accurate; if you are "
        "not sure, say so plainly.\n\n"
        f"Question: {question}\n\nAnswer:")


def _resolve_mode(question, requested):
    """Return (mode, scored, search_method). mode is 'kb' or 'general'.

    requested: 'auto' (default), 'kb' or 'general'.
    Auto: grounded KB answer only when a relevant article exists
    (semantic top relevance >= 50%, or a relevance-filtered keyword hit);
    otherwise general knowledge — so 'what is cloud computing' is answered
    instead of refused, while a Wi-Fi problem still cites the Wi-Fi article.
    """
    requested = (requested or "auto").strip().lower()
    if requested not in ("auto", "kb", "general"):
        requested = "auto"
    if requested == "general":
        return "general", [], "general"
    scored, search_method = search_kb_scored(question)
    if requested == "kb":
        return "kb", scored, search_method
    if scored and (search_method == "keyword" or scored[0][1] >= 50):
        return "kb", scored, search_method
    return "general", [], "general"


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
@throttle_classes([AiThrottle])
def ai_chat(request):
    question = (request.data.get("message") or request.data.get("question") or "").strip()
    if not question:
        return Response({"detail": "message is required."}, status=400)
    mode, scored, search_method = _resolve_mode(
        question, request.data.get("mode"))
    articles = [a for a, _pct in scored]
    titles = [a.title for a in articles]
    sources_detail = [{"title": a.title, "relevance": pct} for a, pct in scored]
    prompt = (_build_general_prompt(question) if mode == "general"
              else _build_prompt(question, articles))
    answer = ollama_generate(prompt)
    cloud = False
    if not answer:
        answer = cloud_generate(prompt)
        cloud = bool(answer)
    if answer:
        source = ("cloud-ai-general" if mode == "general" else "cloud-ai") if cloud else ("ollama-phi3-general" if mode == "general" else "ollama-phi3")
        return _save_and_respond(request, question, answer, source, titles,
                                 sources_detail, search_method, mode)
    if mode == "general" or not articles:
        return _save_and_respond(request, question, _offline_fallback(),
                                 "fallback-offline", [], [], search_method, mode)
    return _save_and_respond(request, question, _structured_fallback(articles),
                             "fallback-kb", titles, sources_detail,
                             search_method, mode)


@api_view(["GET", "DELETE"])
@permission_classes([permissions.IsAuthenticated])
def ai_history(request):
    """List (or clear) only the current user's saved AI chats."""
    qs = AiChatHistory.objects.filter(user=request.user)
    if request.method == "DELETE":
        deleted, _ = qs.delete()
        return Response({"deleted": deleted})
    rows = qs[:50]
    return Response([{
        "id": r.pk, "question": r.question, "answer": r.answer,
        "source": r.source, "mode": r.mode, "articles": r.sources,
        "feedback": r.feedback, "created_at": r.created_at.isoformat(),
    } for r in rows])


CATEGORIES = ["IT Consulting", "Network", "Cloud", "Security", "Support"]
PRIORITIES = ["low", "medium", "high", "critical"]
TEMPLATE_STEPS = {
    "Network": ["Restart the router and check cables.", "Test with another device.",
                "Note when the problem happens and open a ticket with those details."],
    "Security": ["Disconnect the affected device from the network.",
                 "Do not click suspicious links or attachments.",
                 "Open a critical ticket immediately."],
    "Cloud": ["Check the service status page.", "Confirm your internet connection.",
              "Note the exact error message and time."],
    "IT Consulting": ["Write down your current setup and goal.",
                      "Book an appointment with a consultant."],
    "Support": ["Restart the device/application.", "Note the exact error message.",
                "Check the knowledge base for a matching article."],
}


def _fallback_suggest(title, description):
    category, priority = classify_ticket(title, description)
    return {"category": category, "priority": priority,
            "steps": TEMPLATE_STEPS.get(category, TEMPLATE_STEPS["Support"]),
            "source": "fallback-classifier"}


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
@throttle_classes([AiThrottle])
def ticket_suggest(request):
    title = (request.data.get("title") or "").strip()
    description = (request.data.get("description") or "").strip()
    if not title and not description:
        return Response({"detail": "title or description is required."}, status=400)
    prompt = (
        "Classify this IT support ticket. Reply with ONLY a JSON object, no "
        "other text, in exactly this shape:\n"
        '{"category": "Network", "priority": "medium", '
        '"steps": ["step one", "step two", "step three"]}\n'
        f"category must be one of: {', '.join(CATEGORIES)}. "
        f"priority must be one of: {', '.join(PRIORITIES)}.\n\n"
        f"Title: {title}\nDescription: {description}\n\nJSON:")
    text = ollama_generate(prompt)
    if text:
        try:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            data = json.loads(match.group(0)) if match else {}
            category = data.get("category")
            priority = str(data.get("priority", "")).lower()
            steps = data.get("steps")
            if category in CATEGORIES and priority in PRIORITIES \
                    and isinstance(steps, list) and steps:
                return Response({"category": category, "priority": priority,
                                 "steps": [str(s) for s in steps[:5]],
                                 "source": "ollama-phi3"})
        except Exception:
            pass  # fall through to classifier
    return Response(_fallback_suggest(title, description))


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def ai_feedback(request, history_id):
    """POST /api/ai/history/<id>/feedback/ {feedback: helpful|not_helpful}."""
    entry = AiChatHistory.objects.filter(pk=history_id, user=request.user).first()
    if not entry:
        return Response({"detail": "AI chat not found."}, status=404)
    feedback = request.data.get("feedback", "")
    if feedback not in ("helpful", "not_helpful", ""):
        return Response({"detail": "Feedback must be helpful or not_helpful."},
                        status=400)
    entry.feedback = feedback
    entry.save(update_fields=["feedback"])
    return Response({"id": entry.pk, "feedback": entry.feedback})


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
@throttle_classes([AiThrottle])
def ai_chat_stream(request):
    """POST /api/ai/chat/stream/ — Server-Sent Events (v4).

    Events: {"type":"token","text":...} ... then
    {"type":"done","source":...,"articles":[...],"sources_detail":[...],
     "search_method":...,"history_id":...}
    Falls back to chunked KB answer labelled fallback-kb if Ollama fails
    before the first token. Client Stop = abort fetch; partial answer is
    saved to history if any tokens were received."""
    from django.http import StreamingHttpResponse
    question = (request.data.get("message") or request.data.get("question") or "").strip()
    if not question:
        return Response({"detail": "message is required."}, status=400)
    mode, scored, search_method = _resolve_mode(
        question, request.data.get("mode"))
    articles = [a for a, _pct in scored]
    titles = [a.title for a in articles]
    sources_detail = [{"title": a.title, "relevance": pct} for a, pct in scored]
    prompt = (_build_general_prompt(question) if mode == "general"
              else _build_prompt(question, articles))
    user = request.user

    def sse(obj):
        return f"data: {json.dumps(obj)}\n\n"

    def generate():
        nonlocal titles, sources_detail
        parts = []
        source = "ollama-phi3-general" if mode == "general" else "ollama-phi3"
        try:
            for chunk in ollama_generate_stream(prompt):
                parts.append(chunk)
                yield sse({"type": "token", "text": chunk})
            if not parts:
                raise RuntimeError("empty stream")
        except GeneratorExit:
            if parts:
                AiChatHistory.objects.create(
                    user=user, question=question,
                    answer="".join(parts).strip() + "\n[Stopped by user]",
                    source=source, sources=titles, mode=mode)
            raise
        except Exception:
            if not parts:
                cloud_answer = cloud_generate(prompt)
                if cloud_answer:
                    source = "cloud-ai-general" if mode == "general" else "cloud-ai"
                    for word in cloud_answer.split(" "):
                        parts.append(word + " ")
                        yield sse({"type": "token", "text": word + " "})
                elif mode == "general" or not articles:
                    source = "fallback-offline"
                    answer = _offline_fallback()
                    titles, sources_detail = [], []
                else:
                    source = "fallback-kb"
                    answer = _structured_fallback(articles)
                for word in answer.split(" "):
                    parts.append(word + " ")
                    yield sse({"type": "token", "text": word + " "})
            # if partial Phi-3 text exists, keep it honestly as ollama-phi3
        answer = "".join(parts).strip()
        entry = AiChatHistory.objects.create(
            user=user, question=question, answer=answer,
            source=source, sources=titles, mode=mode)
        yield sse({"type": "done", "source": source, "mode": mode,
                   "articles": titles,
                   "sources_detail": sources_detail,
                   "search_method": search_method, "history_id": entry.pk})

    resp = StreamingHttpResponse(generate(), content_type="text/event-stream")
    resp["Cache-Control"] = "no-cache"
    resp["X-Accel-Buffering"] = "no"
    return resp
