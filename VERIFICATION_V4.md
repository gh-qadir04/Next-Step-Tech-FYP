# Verification v4 (2026-12-14, Muse VM)
- Fresh venv install incl. channels 4.2.0 + daphne 4.1.2: OK.
- Migrate (users 0003, knowledgebase 0003, chat 0003), seed twice identical
  (10 tickets/5 requests/4 proposals/5 payments/4 appointments/3 reviews),
  check clean, makemigrations --check no changes. DB: SQLite file in VM
  (labelled honestly; Qadir PC uses existing PostgreSQL nextstep_tech,
  same migrations; earlier versions verified on PostgreSQL).
- Django tests: 19/19 OK (15 v3 + 4 v4: email notification + toggle,
  semantic cosine ranking with mocked embeddings, AI streaming fallback,
  WebSocket connect/presence/typing/message/read via Channels communicator).
- Mock Ollama (tags/generate stream/embeddings): embed_knowledge embedded
  6 articles; AI status embed_available true; AI chat search_method
  semantic, WiFi source relevance 100%, source ollama-phi3.
- Daphne ASGI live on 127.0.0.1:8000: HTTP 200; smoke_test_v4.py against it
  15 passed, 0 failed (logins, analytics, audit, kanban move, marketplace,
  invoice, forgot password, admin users, service review, AI chat +
  streaming, chat room + REST send).
- Frontend npm install + build PASS (JS 315.31 kB); Vite dev HTTP 200.
- Grep: roll number / supervisor absent from frontend src + bundle;
  Phi-3 via Ollama, Offline fallback, Stop, semantic, typing labels present.
Caveats: real Phi-3 + real nomic-embed-text not run in VM (mock only; Phi-3
already confirmed on Qadir PC v2.1-v3, embedding pull is his one-time step);
no live-browser click-through or real-phone test in VM — use
BROWSER_TEST_CHECKLIST_V4.md on his PC; Windows steps not executed in VM;
SMTP not tested with a real mailbox (console + locmem tests only);
WebSocket presence is in-memory single-server (Redis for multi-process).
