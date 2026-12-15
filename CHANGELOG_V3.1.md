# Changelog v3.1 — Highest Professional Polish

Frontend-only release on top of v3.0 Professional. Backend byte-identical
to v3.0 (verified with diff). Earlier versions untouched.

## Removed from the app UI
- Roll number and supervisor text removed from the footer and everywhere
  in the frontend. Academic identity remains in README/documentation only.
- Footer is now: "Next Step Tech — IT Service Management Platform · year".
- Consultant list no longer uses the supervisor's name.
- Browser `confirm()` dialogs removed.

## Added / polished
- Sticky nav: scroll shadow, active-page highlighting (menu + item),
  avatar initials, notification bell with unread count, dropdown preview
  and mark-all-read, Escape/click-outside menu close, mobile hamburger.
- Global search: Search button or Ctrl+K / Cmd+K; searches services,
  knowledge base and your tickets via existing APIs; Escape closes.
- Breadcrumbs + one-line subtitles on main pages, skip-to-content link,
  aria labels, focus-visible rings, inline invalid-field styling.
- Skeleton loading (dashboard, tickets, audit, appointments, ticket
  detail), polished empty states with one action.
- Confirmation modal for delete article/service, deactivate user, cancel
  appointment and clear AI history.
- Pagination on Tickets and Audit Log (10 per page, DRF page params);
  active-filter chips with clear-all on Tickets.
- Ticket status timeline from real ticket data only (created time,
  assignee, status, resolved time), Print ticket button.
- Dashboard KPI cards with relative mini bars; quick actions kept.
- Sticky table headers, row hover, refined toasts/badges/buttons/forms,
  print stylesheet for invoice and ticket detail.
- Simple classic responsive styling and necessary text only, kept.
  Honest badges kept: Phi-3 via Ollama, Offline fallback, System
  acknowledgement, demo payment labelling.

## Fix 2026-12-14: forgot password + service reviews
Forgot password: local demo now shows the reset link on the page (DEBUG + console email only, never with SMTP/production), link uses the actual localhost frontend port, SMTP env settings documented. Service reviews: logged-in users can write/update/delete their own 1-5 star review with comment on a service page; average rating shown; duplicate review updates instead of erroring; others cannot edit/delete it. Backend 15/15 tests OK, frontend build PASS.
