# Verification — v2.1 (run 14 Dec 2026, Muse VM, Ubuntu)

Environment: Python 3.12.3 (VM; Qadir's PC uses 3.13 — same pinned
requirements), Node v24 / npm 10.9.4, PostgreSQL 16.16.
Test database `nextstep_tech_v21` (separate from v1/v2 data), user
`nextstep`. Django confirmed engine `django.db.backends.postgresql`.

## Backend setup
- Fresh venv + `pip install -r requirements.txt`: OK (Django 5.1.4).
- `migrate` on empty DB: all migrations OK, including new
  `ai_assistant.0001_initial` (AiChatHistory) and
  `tickets.0003_ticketattachment` (TicketAttachment).
- `seed_demo` run twice: identical counts both times — 10 tickets,
  5 service requests, 4 proposals, 5 payments, 4 appointments, 3 reviews.
  Idempotent, no duplicates.
- `manage.py check`: no issues. `makemigrations --check --dry-run`:
  no changes detected (all model changes have shipped migrations).
- `manage.py check_overdue_tickets` twice: 1 overdue ticket, 0 new
  notifications each time (dedupe holds).

## Smoke test (`backend/smoke_test_v21.py`, live dev server)
**42/42 PASS with Ollama absent** (honest fallback path), covering:
register/login (user/admin/technician), services, ticket create +
auto-classify + SLA label ("due in 7h 59m"), status change, comment,
appointment + double-booking rejection, demo payment, chat, knowledge
search, dashboard stats; AI status, **structured AI answer** (Likely cause /
Checks to try / When to open a ticket), **source relevance** (Wi-Fi question
cites only "WiFi is slow — what to check first", not phishing), AI history
saved/listed and separate per user, ticket-suggest fallback; role dashboard
summary for user/technician/admin; attachment upload/list/download via
`/media/` URL, `.exe` rejected (400), other user gets 404 on ticket view
and attachment upload; ticket search, category filter, status+priority
filter, sort by priority and by SLA due; seed richness (tickets in all four
Kanban columns, ≥4 proposals, ≥5 payments); overdue-notification dedupe
(exactly 1 unread per ticket after repeated list fetches); marketplace
proposal accept + others rejected; analytics; audit log (including
`ticket.attachment`).

Two real bugs were found and fixed during verification:
1. Lists were capped at 10 rows — v2's `PAGE_SIZE_QUERY_PARAM` setting was
   not a real DRF setting. Fixed with `config/pagination.py`.
2. The smoke test's own appointment collided on rerun; slot now varies.

## Mock Ollama (structured Phi-3 path)
Real Ollama is not installed in the VM, so a local mock implementing
`GET /api/tags` + `POST /api/generate` was used (same approach as v2):
- `/api/ai/status/`: reachable, `phi3:latest` available.
- `/api/ai/chat/`: `source=ollama-phi3`, structured three-heading answer,
  sources = Wi-Fi article only; the mock also asserted the prompt itself
  contains the structured-heading instruction.
- `/api/ai/ticket-suggest/`: `source=ollama-phi3`, Network/high parsed.
- History row saved with `source=ollama-phi3`.
Caveat: real Phi-3 was **not** run in the VM. It was already confirmed
working on Qadir's Windows PC under v2 (badge "Phi-3 via Ollama", warm API
1.07 s); v2.1 changes only the prompt text and response handling, both
verified above. First real-Phi-3 v2.1 answer still needs Qadir's PC check.

## Frontend
- `npm install`: OK (91 packages).
- `npm run build`: PASS, 118 modules, dist JS 284 kB (gzip 89.6 kB).
  New UI strings confirmed in bundle ("Create ticket from this chat",
  "Search tickets", "Upload attachment", "Technician Dashboard",
  "Clear history").
- Vite dev server: HTTP 200 at http://127.0.0.1:5173/.
- No live-browser click-through was done in the VM; UI verified via build,
  dev server and the smoke-tested API. Mobile layout is CSS-checked
  (hamburger nav ≤860 px, Kanban stacks, no horizontal overflow rules),
  not device-tested.

## Packaging
Zip checked clean: top-level folder `next-step-tech-fyp-v2.1`, no
`node_modules`, `.venv`, `__pycache__`, `dist`, `db.sqlite3`, uploaded
`media/`, or exact `backend/.env` (`.env.example` kept).

## Not tested / caveats
- Windows PowerShell steps not executed in the Ubuntu VM (same commands as
  the proven v2 run; Python 3.13 venv path unchanged).
- Real Phi-3 v2.1 answer on Qadir's PC (see above).
- Browser click-through of new UI (nav dropdowns, toasts, attachment
  upload from the page) — API + build verified, clicks await Qadir's run.

## Real Phi-3 on Qadir PC (2026-12-14)
Structured AI answers took about 52-73 seconds on the 8 GB Intel UHD PC and hit the original 30s timeout, correctly falling back. Default OLLAMA_TIMEOUT raised to 120s; retry then returned source=ollama-phi3 with structured answer and Wi-Fi-only source, confirmed by screenshot.
