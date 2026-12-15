# Verification v4.1

Run in the Muse VM (Ubuntu, Python 3.12 venv; Qadir PC: Python 3.13.17,
PostgreSQL). VM database: SQLite file via DATABASE_URL (honestly labelled;
same migrations run on his PostgreSQL).

- Fresh venv install from requirements.txt: OK.
- migrate: all applied incl. ai_assistant 0003, users 0004.
- seed_demo twice: identical counts (10 tickets, 5 requests, 4 proposals,
  5 payments, 4 appointments, 3 reviews), idempotent.
- manage.py check: clean. makemigrations --check: no changes.
- Django tests: 28/28 OK (19 prior + 9 new v4.1: general question ->
  general prompt/label/no sources/history mode; KB Wi-Fi question ->
  grounded with sources; forced general skips KB; offline general ->
  honest fallback-offline; profile fields; avatar upload/remove; invalid
  avatar type rejected; email change wrong/missing password rejected;
  duplicate email rejected, valid change succeeds). Ollama mocked in tests
  (ollama_generate patched); real Phi-3 general answer not run in VM —
  Phi-3 already confirmed on Qadir PC, first v4.1 general answer is his
  browser check.
- Frontend: npm install OK, npm run build PASS; bundle contains
  "General answer — not from knowledge base" and "Save profile".
- Not verified in VM: live-browser click-through, real-phone layout,
  Windows PowerShell steps, real SMTP mailbox.

Manual NayaPay: backend tests 29/29 OK (incl. create pending, duplicate txn rejected, invalid proof rejected, non-admin verify 403, admin approve/reject, invoice txn). Frontend build PASS. VM DB SQLite, Ollama mocked; real transfer/admin verification is a browser check on Qadir PC. No automatic gateway — manual verification only.
