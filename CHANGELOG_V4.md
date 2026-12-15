# Changelog v4 Advanced Professional (2026-12-14)
Based on v3.1 including footer identity removal, forgot-password local
reset link + SMTP env, service reviews. Earlier versions untouched.
Final PDF update and viva slides deliberately NOT done (Qadir: not now).

6. Email: notify() now emails a copy (SMTP if configured, console in dev,
   fail-silent) for ticket created/assigned/status, proposal
   received/accepted/rejected, appointment booked/confirmed/cancelled/
   rescheduled, payment/refund, service request submitted. Per-user
   email_notifications toggle in Profile (migration users 0003).
7. AI streaming: POST /api/ai/chat/stream/ SSE tokens from Ollama
   stream=true, frontend renders gradually, Stop button (AbortController,
   partial answer saved), done event with source/sources/history; chunked
   Offline fallback if Ollama absent. Non-stream endpoint retained.
8. Semantic search: KnowledgeArticle.embedding JSON (migration
   knowledgebase 0003), Ollama /api/embeddings (OLLAMA_EMBED_MODEL default
   nomic-embed-text), `embed_knowledge` command, cosine ranking, source
   relevance % + semantic/keyword label in API/UI, keyword fallback.
9+14. WebSocket chat: Channels 4.2 + Daphne, ws/chat/<room_id>/ JWT auth,
   presence + technician online, typing, read ticks (ChatMessage.read_by,
   migration chat 0003), REST fallback + polling fallback in UI, Vite /ws
   proxy. In-memory channel layer: no Redis locally.
Checklist: BROWSER_TEST_CHECKLIST_V4.md + backend/smoke_test_v4.py.
