# Next Step Tech Services Platform — Final Year Project (v4.1, Ollama Phi-3)

**Author:** Ghulam Qadir, Roll No S23BDOCS1M01212, BS Computer Science,
Session 2023–2027, The Islamia University of Bahawalpur.
**Supervisor:** Mr. Muhammad Akmal.

An end-to-end IT Service Management (ITSM) platform: clients browse an IT
service catalog, request services, open support tickets, book consultant
appointments, chat with support, pay (demo) and read a knowledge base; staff
manage tickets, users and services from an admin dashboard.

Quick start: read **README_RUN_FYP_V4.1.md** (line by line, Windows PowerShell). Demo: **DEMO_GUIDE.md**. Browser proof: **BROWSER_TEST_CHECKLIST_V4.md**. What changed: **CHANGELOG_V4.1.md** (earlier: **CHANGELOG_V4.md** (earlier: CHANGELOG_V3.1.md (earlier: CHANGELOG_V3.md, (earlier: CHANGELOG_V2.2.md, CHANGELOG_V2.1.md, CHANGELOG_V2.md).

## What's new in v4.1

- AI Assistant Auto mode: knowledge-base answer with sources when relevant,
  otherwise a Phi-3 general-knowledge answer labelled "General answer — not
  from knowledge base" (e.g. "What is cloud computing?"). Mode selector:
  Auto / Knowledge base / General knowledge. Streaming/Stop/history/feedback
  in both modes; honest AI-offline message when Ollama is absent.
- Full profile editing: avatar picture upload/remove, company, address,
  About, email change with current-password confirmation.
- DEMO_GUIDE.md: every demo section in viva order.

## Earlier: v4 Advanced Professional

- Email notifications (SMTP when configured, console in development) for
  ticket/proposal/appointment/payment/service-request events; per-user
  Profile toggle. Password reset unchanged (local link in demo mode).
- AI streaming answers (words appear gradually) with Stop button; honest
  Offline fallback streaming if Ollama is absent.
- Semantic knowledge search with embeddings (optional
  `ollama pull nomic-embed-text` + `python manage.py embed_knowledge`),
  source relevance % shown; keyword fallback labelled honestly.
- WebSocket Live Chat: presence (technician online/offline), typing
  indicator, read ticks (sent/read), polling fallback. Backend now runs
  with Daphne ASGI (HTTP + WebSocket on port 8000), no Redis needed locally.
- Service reviews, forgot-password fix and v3.1 polish retained.

## Earlier: v3.1 Highest Professional Polish

Frontend-only polish; backend unchanged from v3.0. Academic identity is in
this README/documentation only — not in the app UI. Footer: "Next Step Tech
— IT Service Management Platform · year".

- Sticky navigation with scroll shadow, active-page highlighting, avatar
  initials, notification bell with unread count + dropdown preview and
  mark-all-read, menus close on Escape/click-outside, mobile hamburger.
- Global search (button or Ctrl+K) across services, knowledge base and
  your tickets, using existing APIs.
- Breadcrumbs + short page subtitles, skip-to-content link, aria labels,
  focus-visible rings.
- Skeleton loading, polished empty states, confirmation modal for
  destructive actions (delete article/service, deactivate user, cancel
  appointment, clear AI history) — no browser confirm dialogs.
- Pagination on Tickets and Audit Log, active-filter chips with clear-all.
- Ticket status timeline (created/assigned/in progress/resolved, honest
  timestamps only), print ticket, dashboard KPI cards with mini bars.
- Sticky table headers, row hover, refined toasts/badges/forms, print
  stylesheet for invoice and ticket detail.

## What's new in v3.0 Professional

- **Reliability**: React error boundary, proper 404 page, favicon + meta
  description, clear API validation messages on forms.
- **Account**: profile phone, change password, forgot/reset password with
  expiring token (dev email prints in the backend terminal, no user
  enumeration).
- **Live Chat**: labelled System acknowledgement, unread counts, room list
  with customer name, last message and time. Human replies only — no fake
  agent.
- **Tickets**: 1–5 customer satisfaction rating after resolution,
  staff-only internal notes, staff CSV export.
- **Appointments**: cancel + reschedule with double-booking protection
  (cancelled slots can be rebooked).
- **Payments**: status filter and a printable invoice/receipt per payment
  (real manual NayaPay payment, admin-verified).
- **Admin**: user search, role change, activate/deactivate with last-admin
  guard; knowledge-base create/edit/delete; audit filters + CSV; analytics
  CSV.
- **AI**: Helpful / Not helpful feedback saved per answer, "Chat with
  technician" escalation, structured Phi-3 answers with honest source
  badges and 120-second timeout.
- **Quality/security**: login/password-reset/AI rate limiting, security
  headers, automated Django tests (`python manage.py test`), GitHub
  Actions CI, optional Docker Compose, `.gitignore`.

## What's new in v2.2

- **Simple classic styling**: deep navy + white + one blue accent, serif
  headings, consistent cards/buttons/forms/badges, no gradients.
- **Fully responsive**: breakpoints at 1024/860/768/640/480 px, hamburger
  navigation, grids and Kanban collapse to one column on phones, tables
  scroll sideways inside their card, touch targets at least 40 px, no
  horizontal page overflow at 360 px width.
- **Less text**: marketing filler, repeated explanations and long helper
  paragraphs removed; headings, labels, errors, empty states and the honest
  Phi-3 / offline-fallback and demo-payment labels kept.
- Frontend only: backend, API and database are unchanged from v2.1.

## What's new in v2.1

- **AI quality**: structured answers (Likely cause / Checks to try / When
  to open a ticket) from Phi-3 and from the KB fallback; relevance-filtered
  sources (a Wi-Fi question no longer cites the phishing article); saved
  per-user AI chat history (`GET/DELETE /api/ai/history/`); "Create ticket
  from this chat" prefill; thinking indicator.
- **UI polish**: grouped dropdown navigation with a mobile hamburger menu,
  role-aware dashboards (`GET /api/dashboard/summary`), loading states and
  toast messages, mobile-safe layout (no horizontal overflow).
- **Richer demo seed**: tickets in every Kanban column, marketplace
  proposals in varied states, payments, appointments, reviews, chat and
  notifications — still idempotent (`seed_demo` twice = no duplicates).
- **Ticket upgrades**: file/image attachments (images/PDF/TXT, max 5 MB,
  owner/staff only), search + status/priority/category filters + sorting,
  SLA countdown labels ("due in 3h 20m"), deduped SLA-overdue
  notifications (also `python manage.py check_overdue_tickets`).
- **Pagination fix**: `?page_size=` up to 100 now really works (Kanban and
  search were silently capped at 10 rows in v2).

## What's new in v2

Cherry-picked from the old zip builds, reimplemented cleanly (see
CHANGELOG_V2.md for the full mapping):

- **AI Assistant — Ollama Phi-3** (`/ai` page, `ai_assistant` app):
  `GET /api/ai/status/`, `POST /api/ai/chat/` (RAG-lite over the knowledge
  base), `POST /api/ai/ticket-suggest/`. Calls local Ollama
  (`OLLAMA_HOST`, default `http://127.0.0.1:11434`; `OLLAMA_MODEL=phi3`)
  with stdlib urllib only. **Runs without Ollama**: answers fall back to
  the knowledge base / keyword classifier and are labelled
  `fallback-kb` / `fallback-classifier`; Phi-3 answers are labelled
  `ollama-phi3`. Install: https://ollama.com/download, then `ollama pull phi3`.
- **Kanban board** (`/kanban`): drag-and-drop + move buttons, `set_status` API.
- **Marketplace proposals** (`/marketplace`, `Proposal` model):
  `GET/POST /api/proposals/`, `POST /api/proposals/{id}/accept/|reject/`,
  open requests via `GET /api/service-requests/?open=true`.
- **Analytics** (`/analytics`, admin): `GET /api/dashboard/analytics`.
- **SLA + audit**: `Ticket.sla_due_at`/`is_overdue` (critical 4h, high 8h,
  medium 24h, low 72h); `AuditLog` + `GET /api/audit/` (admin) + `/audit` page.
- Python **3.13 recommended** (tested path); `psycopg[binary]>=3.2.3`.

## Architecture

```
frontend/  React 18 + Vite (JavaScript) — pages in src/pages, API via axios
           Vite dev proxy: /api and /media -> http://127.0.0.1:8000
backend/   Django 5 + Django REST Framework + SimpleJWT
           PostgreSQL (primary; see backend/.env) — SQLite emergency fallback
           only, with a loud startup warning
```

```
┌──────────────┐   REST + JWT    ┌──────────────┐   SQLAlchemy-free   ┌────────────┐
│ React (5173) │ ──────────────► │ Django (8000)│ ─────────────────► │ PostgreSQL │
└──────────────┘                 └──────────────┘                     └────────────┘
```

## Backend apps

| App | Contents |
|---|---|
| `users` | Custom user (email login, roles user/technician/admin), register/login/JWT, admin user management |
| `services` | Service catalog (CRUD, admin-only write), ServiceRequest |
| `tickets` | Ticket + TicketComment, status workflow, assign, keyword auto-classifier (`tickets/classifier.py`) |
| `appointments` | Appointment booking, double-booking guard, availability endpoint |
| `payments` | Demo checkout (records a completed payment, no real card, no card stored) |
| `knowledgebase` | Knowledge articles, full-text-ish search (`?q=`) |
| `chat` | Chat rooms + messages, REST + polling (no WebSocket/Redis) |
| `notifications` | In-app notifications created on ticket/appointment/payment events |
| `core` | Admin dashboard stats, contact messages, reviews, `seed_demo` command |

## Entity-Relationship (text ERD)

```
User 1───* Ticket *───1 Service (nullable)
User 1───* ServiceRequest *───1 Service
User 1───* Appointment *───1 Service (nullable)
User 1───* Payment *───1 Service (nullable), *───1 Ticket (nullable)
User 1───* ChatRoom 1───* ChatMessage
User 1───* Notification
User 1───* Review *───1 Service
Ticket 1───* TicketComment (author = User)
KnowledgeArticle (standalone)   ContactMessage (standalone)
```

Key fields: User(name, email unique, password ≥ 8, role, date_joined);
Service(title, description, price, category, created_at);
Ticket(title, description, status, priority, auto_category, auto_priority,
assigned_to, created_at, resolved_at); Appointment(consultant, date, time_slot,
status, notes — unique consultant+date+slot); Payment(amount, method, status,
reference `DEMO-…`, payment_date); KnowledgeArticle(title, body, category, tags).

## API table (base `/api`)

| Endpoint | Method | Auth | Description |
|---|---|---|---|
| `/auth/register` | POST | public | Register (password ≥ 8) → JWT |
| `/auth/login` | POST | public | Email + password → JWT |
| `/auth/me` | GET/PATCH | user | Own profile |
| `/auth/users` | GET/PATCH/DELETE | admin | Manage users / roles |
| `/auth/technicians` | GET | staff | Technician list (assign dropdown) |
| `/services/` | GET / POST / PATCH / DELETE | read public, write admin | Catalog, `?category=` / `?q=` |
| `/service-requests/` | GET/POST | user | Request a service |
| `/tickets/` | GET/POST | user | Own tickets (staff: all); `?status=` `?priority=` |
| `/tickets/{id}/assign/` | POST | admin | Assign to technician |
| `/tickets/{id}/set_status/` | POST | staff | Status workflow |
| `/tickets/{id}/comment/` | POST | user | Add comment |
| `/appointments/` | GET/POST | user | Book / list |
| `/appointments/availability/` | GET | user | Free slots for consultant+date |
| `/appointments/{id}/confirm/` | POST | staff | Confirm |
| `/appointments/{id}/cancel/` | POST | user | Cancel |
| `/payments/` | GET/POST | user | Demo checkout / history |
| `/payments/{id}/refund/` | POST | admin | Refund |
| `/knowledge/` | GET/POST | read public, write admin | Search `?q=` |
| `/chat/rooms/` | GET/POST | user | Rooms |
| `/chat/rooms/general` | POST | user | Get-or-create general support room |
| `/chat/rooms/{id}/send` | POST | user | Send message |
| `/chat/messages/?room=` | GET | user | Poll messages |
| `/notifications/` | GET | user | Own notifications |
| `/notifications/{id}/mark_read/` | POST | user | Mark one read |
| `/notifications/mark_all_read/` | POST | user | Mark all read |
| `/contact/` | POST / GET | public create, admin list | Contact form |
| `/reviews/` | GET/POST | user | Service reviews |
| `/dashboard/stats` | GET | admin | Counts, tickets by status/priority, revenue, recent tickets |

| `/ai/status/` | GET | user | Ollama reachable? Phi-3 pulled? |
| `/ai/chat/` | POST | user | AI answer, `source` = ollama-phi3 / fallback-kb |
| `/ai/ticket-suggest/` | POST | user | Category/priority/steps suggestion |
| `/proposals/` | GET/POST | user/tech | Marketplace proposals |
| `/proposals/{id}/accept/` | POST | owner | Accept (others rejected, request in progress) |
| `/proposals/{id}/reject/` | POST | owner | Reject proposal |
| `/dashboard/analytics` | GET | admin | Analytics aggregates |
| `/audit/` | GET | admin | Audit trail |

## Module → use-case mapping (SRS UC-1 … UC-11)

| Use case | Implemented as |
|---|---|
| UC-1 User registration/login | `users` — register/login/JWT, roles |
| UC-2 Service catalog | `services` — CRUD, search/filter by category |
| UC-3 Service request | `services.ServiceRequest` + form on service detail page |
| UC-4 Appointment booking | `appointments` — consultant/date/slot, double-booking guard |
| UC-5 Ticket management | `tickets` — create/list/filter, comments, status workflow, assign |
| UC-6 Live chat support | `chat` — rooms + messages, 5 s polling |
| UC-7 Knowledge base | `knowledgebase` — searchable articles |
| UC-8 Admin dashboard | `core.dashboard_stats` + Admin page (users/services/tickets/contacts) |
| UC-9 Contact form | `core.ContactMessage` + Contact page |
| UC-10 Notifications | `notifications` — in-app, created on ticket/appointment/payment events |
| UC-11 Payment gateway | `payments` — **demo checkout** (no real money, no card stored) |

## AI ticket classification (no ML library)

`tickets/classifier.py` is a deterministic keyword-rule table: words in the
title/description map to a category and a suggested priority (e.g. *wifi /
network* → Network, *hack / breach* → Security + critical). It runs at ticket
creation, fills `auto_category` / `auto_priority`, and is fully explainable in
a viva. No scikit-learn, no model file, no external service.

## Switching / configuring PostgreSQL

PostgreSQL is the primary database. Copy `backend/.env.example` to
`backend/.env` and set `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`,
`DB_PORT` (defaults: `nextstep_tech` / `nextstep` / `nextstep123` /
`localhost` / `5432`). Alternatively set a full `DATABASE_URL`
(`postgres://user:pass@host:5432/dbname`), which overrides the `DB_*` values.
See START_HERE.md Step 1 for the exact `psql` commands on Windows, Ubuntu
and macOS.

## Demo mode notes

- **Payments are DEMO:** no real card is charged, no card number is stored;
  the checkout form accepts any test card (e.g. `4242 4242 4242 4242`).
- **Email** uses Django's console backend: mail prints to the backend
  terminal instead of being sent (no SMTP needed).
- **Chat** polls the REST API every 5 seconds — no WebSocket server needed.
- The `SECRET_KEY` in `.env.example` is a development key only.

## Verification

See **VERIFICATION.md** for the exact commands run and their results
(migrations, seed, smoke test, frontend build).

Manual NayaPay: receiving account is set by NAYAPAY_ACCOUNT_NAME / NAYAPAY_ACCOUNT_NUMBER in backend/.env (defaults already configured, number masked here your NayaPay number). Admin verifies transfers on the Payments page.

## v4.2
PKR Rs 1 pricing, login polish, admin service price edit. See CHANGELOG_V4.2.md and README_RUN_FYP_V4.2.md.

## v6 Premium Professional
Premium classic styling, SVG icons, split hero, mobile bottom nav, NayaPay steps. See README_RUN_FYP_V6.md.

## v7
AI assistant-ui style, Help Center, System Status, Notifications, Saved Services, Settings. See README_RUN_FYP_V7.md.

## v8 Final Professional
See README_RUN_FYP_V8.md and CHANGELOG_V8.md.

## v9
Advanced: dark mode, analytics charts, smart tickets, calendar, permissions, export center, command palette. See README_RUN_FYP_V9.md.

## v10 Final
No dark mode. Transparent animated AI logo. See README_RUN_FYP_V10.md.

## v11 GitHub-safe
NayaPay number in local .env only. See README_RUN_FYP_V11.md.
