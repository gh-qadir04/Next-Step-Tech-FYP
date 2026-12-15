# Changelog — v3.0 Professional

Based on v2.2 including its fixes: `useEffect(() => { load(); })` in
Chat/Appointments/Payments/TicketDetail/Knowledge, BrowserRouter future
flags, `OLLAMA_TIMEOUT=120`. Simple classic responsive styling kept;
necessary text only. No Stripe/WebSockets/Redis/Celery/OAuth/microservices.

## Reliability / UX
- React error boundary with reload/home, proper 404 page, favicon,
  meta description, shared `apiError()` form validation messages,
  CSV download helper, loading/empty/error states where missing.

## Account
- `User.phone` (migration users 0002), profile edit name/phone.
- Change password; forgot/reset password with Django token generator,
  1-hour expiry, console email in dev, no user enumeration.

## Live Chat
- `ChatMessage.is_system`, nullable sender, `ChatRoomRead` (chat 0002).
- Labelled System acknowledgement on opening general chat / first
  customer message while waiting for staff; never duplicated, no fake
  human replies. Unread counts, customer name, last message + time.

## Tickets
- `TicketRating` (1–5 + comment, owner-only, resolved/closed only) and
  staff-only `InternalNote` (tickets 0004); customers never see notes.
- Staff CSV export (`GET /api/tickets/export-csv/`). Assign UI retained.

## Appointments / Payments
- Cancel + reschedule with double-booking check; conditional unique
  constraint so cancelled slots can be rebooked (appointments 0002).
- Payment status filter; printable invoice view + invoice API.

## Admin / AI
- User search, role change, activate/deactivate; cannot deactivate self
  or remove the last active admin. Knowledge-base CRUD in Admin
  (knowledgebase 0002 `updated_at`). Audit action/actor/search filters +
  CSV. Analytics CSV.
- AI Helpful/Not helpful feedback saved (`AiChatHistory.feedback`,
  ai_assistant 0002), history shows feedback, "Chat with technician" link.

## Security / quality
- DRF throttles: login 30/min, password reset 10/min, AI 60/min.
- Security headers; secure cookies/HSTS when DEBUG=False.
- Automated tests: `backend/core/tests.py` (15 tests).
- GitHub Actions CI (PostgreSQL backend tests + frontend build),
  optional `docker-compose.yml`, `.gitignore`.
- Seed: demo rating, demo internal note, demo phone numbers (idempotent).
