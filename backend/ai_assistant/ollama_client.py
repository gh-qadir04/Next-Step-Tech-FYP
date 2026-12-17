"""Ollama Phi-3 client using only the Python standard library.

Talks to a LOCAL Ollama server (default http://127.0.0.1:11434):
  GET  /api/tags      -> installed models
  POST /api/generate  -> {model, prompt, stream: false} -> {response: "..."}

Every failure (Ollama not installed, server down, model not pulled,
timeout, bad JSON) returns None / a status dict instead of raising, so the
API layer can fall back to the knowledge base. The project must run
perfectly with Ollama absent.
"""
import json
import urllib.error
import urllib.request

from django.conf import settings


def _get_json(path, timeout=3):
    req = urllib.request.Request(settings.OLLAMA_HOST + path, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def ollama_status():
    """Return {reachable, model, model_available, models, host, detail}."""
    base = {"reachable": False, "model": settings.OLLAMA_MODEL,
            "embed_model": settings.OLLAMA_EMBED_MODEL, "embed_available": False,
            "model_available": False, "models": [], "host": settings.OLLAMA_HOST,
            "detail": "Ollama not reachable — using knowledge-base fallback."}
    try:
        data = _get_json("/api/tags", timeout=3)
    except Exception as exc:  # offline / not installed / timeout
        base["detail"] = f"Ollama not reachable ({type(exc).__name__}) — using knowledge-base fallback."
        return base
    models = [m.get("name", "") for m in data.get("models", [])]
    wanted = settings.OLLAMA_MODEL
    available = any(m == wanted or m.startswith(wanted + ":") for m in models)
    embed_wanted = settings.OLLAMA_EMBED_MODEL
    embed_available = any(m == embed_wanted or m.startswith(embed_wanted + ":") for m in models)
    return {"reachable": True, "model": wanted, "model_available": available,
            "embed_model": embed_wanted, "embed_available": embed_available,
            "models": models, "host": settings.OLLAMA_HOST,
            "detail": ("Phi-3 ready via Ollama." if available else
                       f"Ollama is running but model '{wanted}' is not pulled. "
                       f"Run: ollama pull {wanted}")}


def ollama_generate(prompt):
    """Return the model's text, or None on any failure."""
    if not settings.OLLAMA_HOST:
        return None
    payload = json.dumps({"model": settings.OLLAMA_MODEL, "prompt": prompt,
                          "stream": False}).encode()
    req = urllib.request.Request(settings.OLLAMA_HOST + "/api/generate",
                                 data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=settings.OLLAMA_TIMEOUT) as resp:
            data = json.loads(resp.read().decode())
    except Exception:
        return None
    text = (data.get("response") or "").strip()
    return text or None


def ollama_generate_stream(prompt):
    """Yield text chunks from Ollama stream=true. Raises on failure before
    or during streaming so the caller can fall back / report honestly."""
    if not settings.OLLAMA_HOST:
        raise RuntimeError("Ollama not configured")
    payload = json.dumps({"model": settings.OLLAMA_MODEL, "prompt": prompt,
                          "stream": True}).encode()
    req = urllib.request.Request(settings.OLLAMA_HOST + "/api/generate",
                                 data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=settings.OLLAMA_TIMEOUT) as resp:
        for raw in resp:
            line = raw.decode().strip()
            if not line:
                continue
            data = json.loads(line)
            chunk = data.get("response") or ""
            if chunk:
                yield chunk
            if data.get("done"):
                break


def ollama_embed(text):
    """Return embedding vector list via /api/embeddings, or None."""
    if not settings.OLLAMA_HOST:
        return None
    payload = json.dumps({"model": settings.OLLAMA_EMBED_MODEL,
                          "prompt": text}).encode()
    req = urllib.request.Request(settings.OLLAMA_HOST + "/api/embeddings",
                                 data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode())
    except Exception:
        return None
    vec = data.get("embedding")
    return vec if isinstance(vec, list) and vec else None



CLOUD_LAST_ERROR = ""


def cloud_generate(prompt):
    """Gemini free cloud fallback. Returns text or None. Key from env only."""
    key = getattr(settings, "GEMINI_API_KEY", "")
    if not key:
        return None
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 350},
    }).encode()
    models = [settings.GEMINI_MODEL]
    for model in dict.fromkeys(models):
        text = _gemini_once(key, model, payload)
        if text:
            return text
    return None


def _gemini_once(key, model, payload):
    url = ("https://generativelanguage.googleapis.com/v1beta/models/"
           + model + ":generateContent")
    req = urllib.request.Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("x-goog-api-key", key)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
    except Exception as exc:
        global CLOUD_LAST_ERROR
        CLOUD_LAST_ERROR = f"{model}: {type(exc).__name__} {getattr(exc, 'code', '')}".strip()
        return None
    try:
        parts = data["candidates"][0]["content"]["parts"]
        text = "".join(part.get("text", "") for part in parts).strip()
    except Exception:
        return None
    return text or None
