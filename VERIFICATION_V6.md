# Verification v6
- Fresh venv install, migrate, seed_demo twice (idempotent), check clean, makemigrations --check clean. VM DB: SQLite via DATABASE_URL (labelled); Qadir PC uses existing PostgreSQL.
- Django tests: 29/29 OK.
- Frontend build PASS (CSS 30.41 kB, JS 344.59 kB).
- Bundle greps: Rs 1, NayaPay, Pending verification, Support overview, Submit proof present; Demo card, roll number, supervisor absent.
- CSS audit: 17 media-query blocks incl. reduced-motion; overflow safeguards retained.
- Caveats: no live-browser/phone test in VM; real Rs 1 NayaPay transfer + visual check on Qadir PC. Manual verification, not automatic gateway.
