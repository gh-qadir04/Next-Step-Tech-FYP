# Verification — v5 Highly Professional

Run in the Muse VM on 2026-12-15. VM database was SQLite via
`DATABASE_URL` (honestly labelled); Qadir's PC uses existing PostgreSQL
`nextstep_tech` with the same migrations. Ollama mocked in tests as before;
real Phi-3/nomic-embed-text already confirmed on Qadir's PC in v4/v4.1.

## Backend
- Fresh venv install OK (Django 5.1.4, Channels/Daphne included).
- Migrate OK including `payments 0003_nayapay_only`.
- `seed_demo` twice: identical counts (10 tickets, 5 requests, 4 proposals,
  5 payments, 4 appointments, 3 reviews) — idempotent.
- `manage.py check` clean; `makemigrations --check` no changes.
- Django tests: **29/29 OK**, including new assertion that demo/card
  checkout creation is rejected (HTTP 400), manual NayaPay
  submit/duplicate/proof/verify approve+reject, and historical
  card-method invoice still readable.

## Frontend
- `npm install` OK; `npm run build` PASS (CSS 21.72 kB, JS 337.95 kB).
- Vite dev server HTTP 200 (test port, stopped).
- Bundle grep: "Submit NayaPay payment", "Pending verification",
  "Frequently asked questions", "Privacy policy", "Terms of service",
  "Why choose Next Step Tech", "How it works" present;
  **"Demo card" and "Pay Now (Demo)" absent** — no demo checkout.
- Roll number / supervisor name absent from UI source and bundle.
  Demo credentials are not displayed (login role buttons fill only).
- Responsive CSS audit: 12 media-query blocks
  (1024/860/768/640/480 + print), overflow-x safeguards retained,
  footer/contact/hero grids collapse on small screens.

## Caveats
- No live-browser or real-phone test in VM; first visual check on
  Qadir's PC (Home, footer links, About/FAQ/Privacy/Terms, NayaPay Rs 1
  checkout + admin approval).
- Payment is manual NayaPay verification, not an automatic gateway.
- Windows PowerShell steps not executed in VM; same proven pattern,
  Daphne command unchanged.
