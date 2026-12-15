# Verification v4.2
- Fresh venv install, migrate (incl. services 0003, appointments 0003), seed twice idempotent, check clean, makemigrations --check clean. VM DB SQLite via DATABASE_URL; Qadir PC uses PostgreSQL.
- All 8 seeded services price = 1.00 verified in DB.
- Django tests 29/29 OK. Frontend build PASS; bundle contains Rs/PKR, Demo accounts, Show password. Roll number/supervisor absent from frontend src + index.html. No USD labels in UI/backend (migrations history excluded).
- Caveats: no live-browser/phone test in VM; real Rs 1 NayaPay transfer + admin approval is Qadir PC check; re-running seed_demo resets seeded service prices to Rs 1.
