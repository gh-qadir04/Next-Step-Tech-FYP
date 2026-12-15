# Verification — v3.0 Professional

Environment: Muse VM, PostgreSQL 16.16, separate database
`nextstep_tech_v3`, Python 3.12 venv, Node frontend build.
Ollama absent for fallback/smoke; mock Ollama for the Phi-3 path.
Real Phi-3 was already confirmed on Qadir's Windows PC under v2.1/v2.2.

## Actually run

- Fresh venv install from `backend/requirements.txt`: OK (Django 5.1.4).
- Migrations generated and applied: users 0002 (phone), chat 0002
  (is_system/sender/ChatRoomRead), tickets 0004 (rating/internal note),
  ai_assistant 0002 (feedback), appointments 0002 (conditional slot
  constraint), knowledgebase 0002 (updated_at).
- `seed_demo` twice: identical counts — 10 tickets, 5 service requests,
  4 proposals, 5 payments, 4 appointments, 3 reviews (idempotent).
- `manage.py check`: no issues. `makemigrations --check`: no changes.
- Automated tests: `python manage.py test` — **15 tests, OK** (auth,
  change/forgot/reset password, ticket permissions/rating/internal-note
  privacy, proposal accept, AI fallback/history/feedback, chat ack/unread,
  appointment reschedule double-book, payment filter/invoice, admin
  guards/search, KB CRUD, audit/analytics CSV, throttle config).
- Smoke test `backend/smoke_test_v3.py` against live server, Ollama
  absent: **44 passed, 0 failed** (register/login, phone, forgot/reset
  guards, change password, services, ticket classify, AI structured
  fallback + source relevance + feedback/history, chat ack/unread,
  assign/internal note privacy/resolve/rating/CSV, appointment
  reschedule/cancel, demo payment/filter/invoice, marketplace proposal,
  admin guard/search, KB CRUD, audit/analytics CSV, dashboard summary).
- Mock Ollama (`/api/tags` + `/api/generate`): status reachable,
  `phi3:latest`, chat `source=ollama-phi3`, structured answer, Wi-Fi-only
  source. Mock asserted the structured prompt headings.
- Frontend: `npm install` OK, `npm run build` PASS (123 modules),
  Vite dev server HTTP 200. Necessary labels grepped present
  (Phi-3 via Ollama, Offline fallback, Chat with technician,
  Internal notes (staff only), Export tickets CSV, Forgot password,
  Print invoice). Responsive CSS: 6 media-query blocks retained.

## Caveats / not tested

- Real Ollama Phi-3 not run in this VM (mock only); first v3 real answer
  is on Qadir's PC. Structured answers took ~52–73 s there under v2.1,
  hence the 120 s timeout.
- Windows PowerShell steps not executed in the VM; same proven pattern as
  v2.1/v2.2 with Qadir's exact Downloads paths.
- No live-browser click-through or real-phone test in the VM;
  responsiveness is CSS-audited and was device-view tested by Qadir
  under v2.2.
- Docker Compose and GitHub Actions files are provided but were not
  executed here; local Windows run remains the primary path.
- Password-reset email is console-backend in development.
