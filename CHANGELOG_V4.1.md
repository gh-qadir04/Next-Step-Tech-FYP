# Changelog v4.1

Based on v4. Earlier versions untouched. No PDF/viva changes.

## AI Assistant: general questions answered
- Auto mode (default): relevant knowledge-base article -> grounded Phi-3
  answer with sources/relevance as before; no/low relevance -> Phi-3
  general-knowledge answer labelled "General answer — not from knowledge
  base", no fake sources. "What is cloud computing?" now answers instead
  of refusing.
- Mode selector in UI: Auto / Knowledge base / General knowledge.
- General format: Short answer / Key points / Example; IT problems keep
  Likely cause / Checks to try / When to open a ticket.
- Streaming + Stop + history + feedback work in both modes; history records
  mode and source (ollama-phi3 / ollama-phi3-general / fallback-kb /
  fallback-offline).
- Ollama offline + no KB match: honest "AI offline" message, no invention.

## Profile: add/edit
- Avatar upload (PNG/JPG/GIF/WebP, max 2 MB, preview, remove, initials
  fallback; navbar shows the picture), name, phone, company, address,
  About/bio. Email change with current-password confirmation + uniqueness.
  Role read-only; email-notifications toggle and change password retained.
- Migrations: ai_assistant 0003 (mode), users 0004 (profile fields).

## Demo guide
- DEMO_GUIDE.md: every demo section in viva order, demo accounts/seed data,
  demo payment, AI KB + general demo, two-account Live Chat, Kanban/
  Marketplace/Analytics/Audit/attachment/forgot password/admin/reviews/
  profile steps, what to say, honest limits, reseed/reset note.

## Manual NayaPay payment
Checkout method choice: Demo card / NayaPay transfer (manual). Receiving account env-configurable (NAYAPAY_ACCOUNT_NAME/NUMBER, defaults set; shown only to logged-in customers). Transaction ID + optional proof upload (image/PDF <=5MB), duplicate transaction ID rejected, Pending verification status, admin approve/reject with note, notifications/email on submit/approve/reject, invoice shows method/status/transaction ID.
