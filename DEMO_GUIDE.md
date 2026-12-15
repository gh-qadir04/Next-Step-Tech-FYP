# Next Step Tech — Demo Guide (v4.1)

How to complete every demo section, in viva order. Keep both server windows
open: Daphne backend on 8000, Vite frontend on 5173 (or the `Local:` port).

## Demo accounts (seeded by `python manage.py seed_demo`)

| Role | Email | Password |
|---|---|---|
| Admin | admin@nextstep.tech | Admin123! |
| Technician | tech@nextstep.tech | Tech123! |
| Client | user@nextstep.tech | User123! |

`seed_demo` also creates demo services, knowledge articles, tickets in every
Kanban column, service requests + proposals, payments, appointments, reviews
and chat rooms. It is safe to re-run (idempotent, does not duplicate).
To reset demo data before a viva: re-run `seed_demo`; for a completely clean
database, recreate the PostgreSQL database, then migrate + seed again.

## 1. Home + Services + review (2 min)
Open Home, then Services. Open one service, read its description and reviews
with average rating. Log in as client, choose 5 stars, write a comment,
Submit review. Say: "Users review services; one review per user, posting
again updates it."

## 2. Profile (1 min)
Profile page: upload a profile picture (PNG/JPG, max 2 MB), set company,
address and About, Save profile — picture appears in the top navigation.
Email change asks for the current password. Role is read-only.

## 3. AI Assistant (3 min)
Warm the model first in PowerShell: `ollama run phi3 "Say hello in one sentence."`
- Mode **Auto**, ask: "My WiFi is slow, what should I check first?"
  Answer streams gradually, badge **Phi-3 via Ollama — knowledge base**,
  sources with relevance %. Say: "Grounded in our knowledge base."
- Ask: "What is cloud computing?" Badge **General answer — not from
  knowledge base**, Short answer / Key points / Example. Say: "No KB article
  matches, so Phi-3 answers from general knowledge and the label says so."
- Press **Stop** during a long answer to show streaming control.
- Helpful / Not helpful, Create ticket from this chat, Clear history.
- Honest limit: structured Phi-3 answer takes about a minute on an 8 GB PC;
  if Ollama is off, KB fallback or an honest "AI offline" message appears.

## 4. Tickets + Kanban + attachment (2 min)
Client: Tickets → Suggest with AI (Phi-3) → Create Ticket; note auto
category, priority and SLA countdown. Open the ticket, add a comment, upload
an attachment (image/PDF/TXT, max 5 MB). Kanban Board: drag/move the ticket
Open → In Progress, refresh — it stays. Technician/admin can assign, add
internal notes (customers cannot see them) and export CSV. After resolving,
the client can rate satisfaction 1–5.

## 5. Marketplace (2 min)
Client submits a service request. Log in as technician (second/incognito
window), Marketplace → submit a proposal (price, days, message). Back as
client, Accept the proposal — others are rejected, request moves to
In Progress, notifications appear.

## 6. Live Chat — two accounts (2 min)
Client window: Chat → Open General Support Chat → send a message. A labelled
**System** acknowledgement appears (not a fake human). Technician window:
open the same room, reply. Show presence (technician online), typing
indicator and read ticks ✓ sent / ✓✓ read. WebSocket via Daphne, polling
fallback if the socket drops.

## 7. Appointments (1 min)
Book a consulting appointment, then try the same consultant/date/slot again —
double booking is rejected. Reschedule and cancel from the list; a cancelled
slot can be rebooked.

## 8. Payment + invoice (2 min)
Payments → choose a service. Real payment only — manual NayaPay transfer
(no demo/card checkout):
- Checkout shows the receiving account
  (Ghulam Qadir, your NayaPay number) with a copy button. Customer sends the
  amount in the NayaPay app, then submits the transaction ID and an
  optional screenshot. Status: **Pending verification**. Log in as admin
  → Payments → awaiting-verification section → check the money arrived →
  Approve (completed) or Reject with a note. This is manual verification,
  not an automatic payment gateway.
Open the printable invoice (method, status, transaction ID). Filter by status.

## 9. Forgot password (1 min)
Logout → Forgot password → enter user@nextstep.tech. In local demo mode the
reset link appears on the page (and in the backend terminal); with SMTP
configured it is emailed instead. Open the link, set a new password, log in.
Then change it back in Profile if you want the demo password restored.

## 10. Admin: Analytics, Audit, Users, Knowledge Base (2 min)
Log in as admin. Analytics: real charts + CSV export. Audit Log: filter by
action/actor, export CSV. Admin Panel: search users, change a role,
deactivate a user (guards stop removing yourself or the last admin).
Knowledge Base: create/edit/delete an article, then re-run
`python manage.py embed_knowledge` so semantic search includes it.

## Honest limits to state
Payment is manual NayaPay verification (no automatic gateway); local Phi-3 timing on 8 GB; semantic search needs
`ollama pull nomic-embed-text` (keyword fallback otherwise); email is console
unless SMTP is configured; single local server (in-memory channel layer,
Redis only for multi-process production); general AI answers are labelled
not-from-knowledge-base and can be wrong — KB answers cite sources.

## Prices
All services are Rs 1 (PKR). Admin changes price later: Admin Panel → Services → Edit → Price (PKR) → Save. Re-running seed_demo resets seeded services to Rs 1.
