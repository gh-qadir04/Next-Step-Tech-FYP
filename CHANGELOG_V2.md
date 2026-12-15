# CHANGELOG V2 — Next Step Tech Services Platform

Author: Ghulam Qadir, Roll No. S23BDOCS1M01212, BS Computer Science 2023–2027,
Islamia University of Bahawalpur. Supervisor: Mr. Muhammad Akmal.

V2 starts from the working v1 (Django 5 + DRF + JWT, React + Vite,
PostgreSQL primary) and cherry-picks the best sections from the old zip
builds, reimplemented cleanly in v1's architecture. No code was copied
blindly from the old zips — they were broken or needed heavy services.

## Cherry-picked features

| V2 feature | Came from (old zip) | How it was reimplemented |
|---|---|---|
| **Ollama Phi-3 AI Assistant** (headline, user request) | AI/RAG ideas in Kimi React-Django (`ai/rag_engine.py`), `nextstep_tech_services` (`ai_module/rag.py`, AIChat page) | New `ai_assistant` Django app. Stdlib `urllib` calls local Ollama `POST /api/generate` (model `phi3`) + `GET /api/tags`. RAG-lite: knowledge-base keyword search first, articles passed as context. Honest fallback to KB / keyword classifier when Ollama is offline — project runs without Ollama. |
| AI ticket suggestion ("Suggest with AI") | Ticket AI classifier in Kimi React-Django, `ai_module/classifier.py` | `POST /api/ai/ticket-suggest/` asks Phi-3 for JSON category/priority/steps, robust parsing, falls back to v1 keyword classifier + template steps. Button on ticket-create form fills priority and shows steps. |
| Kanban board | `nextsteptech_fyp` KanbanBoard, `next_step_tech_platform` AdminKanbanBoard | React Kanban page, 4 columns, HTML5 drag-and-drop + move buttons, existing `set_status` API, permission-aware. |
| Marketplace + proposals | `marketplace`/`MarketplaceHub`/proposal in `nextsteptech_fyp` + `next_step_tech_platform` | New `Proposal` model + API (technician creates, owner accepts/rejects; accepting rejects others, request → In Progress, notifications + audit). Marketplace page + seeded open requests/proposal. |
| Analytics | Kimi Analytics / AnalyticsPage | `GET /api/dashboard/analytics` (admin) + Analytics page with CSS bar charts from real data. |
| SLA due dates + overdue badge | SLA sections in `nextsteptech_fyp` | `Ticket.sla_due_at` from priority (critical 4h, high 8h, medium 24h, low 72h), `is_overdue`, shown in ticket list/detail/Kanban. |
| Audit log | `audit/` in `nextsteptech_fyp` | `AuditLog` model written on ticket create/status/assign, proposal create/accept/reject, payment create, appointment create/cancel. Admin Audit page + `GET /api/audit/`. |
| Notifications unread badge | v1 (kept) | Already in v1 navbar; kept working. |

## Fixes carried into v2

- `psycopg[binary]>=3.2.3` in requirements (v1 pin 3.2.1 has no Python 3.13
  wheel; user is on Python 3.13.17).
- `.env.example` gains `OLLAMA_HOST`, `OLLAMA_MODEL=phi3`, `OLLAMA_TIMEOUT`.
- Migrations shipped for all new/changed models — fresh checkout only
  needs `migrate`.
- Pagination accepts `?page_size=` (Kanban/Marketplace lists).

## Deliberately NOT taken, and why

| Not taken | Why |
|---|---|
| Redis, Celery | Extra servers to install/run; a main reason old zips failed on a normal laptop. Nothing here needs a task queue. |
| Django Channels / WebSockets | Chat works by REST polling (5 s); no channel layer/Redis needed. |
| OAuth / social login, 2FA | Needs external app registration/keys; JWT email login covers the SRS. |
| Stripe real payments | Needs real keys and compliance; demo checkout is labelled demo, no card stored. |
| scikit-learn ML classifier | Heavy dependency + model file; Phi-3 + explainable keyword fallback covers it. |
| Microservices / API gateway (`nextstep-tech-advanced`) | Splitting one FYP into services multiplies run failures; one Django backend is the right size. |

## Honest limits (same as v1, plus AI)

- Payments are DEMO only. Chat is REST polling, not WebSockets.
- Ticket classification fallback is keyword rules, not ML.
- Phi-3 runs locally through Ollama on the user's PC. Without Ollama,
  AI answers come from the knowledge base and are labelled fallback.
- PostgreSQL is the primary database; SQLite is emergency fallback only.
