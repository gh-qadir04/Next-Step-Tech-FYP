# Changelog — v2.1 (from v2)

v2.1 is a polish/quality release on top of the working v2 (Ollama Phi-3,
Kanban, Marketplace, Analytics, SLA, Audit). v1 and v2 folders are untouched;
v2.1 lives in its own folder/zip and reuses the same PostgreSQL database
(`nextstep_tech`) — `migrate` only adds the two new tables below.

## AI quality
- Structured AI chat answers with exactly three headings — **Likely cause**,
  **Checks to try** (numbered), **When to open a ticket** — both in the
  Phi-3 prompt (capped at ~180 words for an 8 GB PC) and in the
  knowledge-base fallback answer.
- Relevance-filtered KB sources: title hits weigh 3, tag hits 2, body hits
  1; an article is cited only with ≥2 matched question words (or one strong
  title/tag word) and ≥40% of the best score. A Wi-Fi question now cites
  only "WiFi is slow — what to check first", not the phishing article.
  No relevant article ⇒ empty sources, honest "not sure" answer.
- Saved AI chat history per user: new `AiChatHistory` model
  (`ai_assistant` migration `0001_initial`), `POST /api/ai/chat/` saves
  question/answer/source/sources, `GET /api/ai/history/` lists your own
  latest 50, `DELETE /api/ai/history/` clears them. AI page reloads history.
- "Create ticket from this chat" button under each AI answer — opens the
  Tickets page prefilled with the question + AI answer.
- Animated "Thinking…" indicator while the AI request is in flight.
- Ollama stays optional; fallback never returns 500 and is always labelled.

## UI polish
- Grouped dropdown navigation (Services / Support / Admin) replacing the
  crowded two-row bar; hamburger menu on mobile widths; Admin menu holds
  Analytics, Audit Log and Admin Panel.
- Role-aware dashboard: new `GET /api/dashboard/summary` returns different
  cards for user / technician / admin, with matching quick links.
- Loading states on Dashboard, Tickets, Kanban, Marketplace, Knowledge,
  Appointments and Payments; toast messages for ticket create, proposal
  submit/accept/reject, attachment upload and AI errors.
- Mobile CSS: no horizontal overflow (nav, tables, Kanban stacks to one
  column), long words wrap inside cards.

## Richer demo seed (still idempotent)
- `seed_demo` now also creates, with stable `[Demo]` titles and
  `get_or_create` natural keys: 8 extra tickets across Open / In Progress /
  Resolved / Closed with varied priority/category/assignee and SLA dates
  (one overdue, several due soon), ticket comments, 3 more service requests
  with pending/accepted/rejected proposals, 4 more payments
  (completed/pending/refunded), 3 more appointments, 3 reviews, a seeded
  chat conversation and notifications. Two extra demo people
  (`client2@nextstep.tech` / `User123!`, `tech2@nextstep.tech` / `Tech123!`);
  the three main demo logins are unchanged.
- Running `seed_demo` twice creates no duplicates and never overwrites
  existing rows (backdating/SLA are set only on first creation).

## Ticket upgrades
- Attachments: new `TicketAttachment` model (`tickets` migration
  `0003_ticketattachment`), `POST/GET /api/tickets/{id}/attachments/`
  (multipart field `file`), images/PDF/TXT only, max 5 MB, owner/staff only
  (another user gets 404). Files under `backend/media/`, served at `/media/`
  in dev; Vite proxies `/media`. Upload + list on the ticket detail page.
- Search/filter/sort on `GET /api/tickets/`: `?search=`, `?status=`,
  `?priority=`, `?category=`, `?ordering=` (`created_at`, `priority` by
  urgency rank, `sla_due_at`, each optionally `-`-prefixed). Matching
  controls on the Tickets page.
- SLA countdown: API fields `sla_label` ("due in 3h 20m" / "overdue by
  2d 1h") and `sla_seconds_remaining`, shown on ticket list, detail,
  Kanban and dashboard.
- SLA-overdue notifications: created when the ticket list/detail is fetched
  and by `python manage.py check_overdue_tickets`; deduped to at most one
  unread overdue notification per ticket per day for owner and assignee.
  No Celery/Redis.

## Fixes
- Pagination: v2's `PAGE_SIZE_QUERY_PARAM` settings key was not a real DRF
  setting, so `?page_size=100` was silently ignored and lists (Kanban,
  search) were capped at 10 rows. v2.1 adds `config/pagination.py`
  (`StandardPagination`, `page_size` up to 100).

## Not added (deliberately)
Real Stripe payments, WebSockets/Channels, Redis/Celery, OAuth,
microservices — the complexity that broke the earlier builds. Payments stay
demo-only, chat stays REST polling, classification stays keyword rules,
PostgreSQL stays the primary database (SQLite emergency fallback only).
