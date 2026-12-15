# Run Next Step Tech v4.2 — line by line (Windows PowerShell)

One block at a time. Stop at the first error and paste the exact error.
Paste blocks into PowerShell, then paste the output back.

## 1. Extract + check paths
Download `Next-Step-Tech-FYP-v4.2.zip`, right-click → Extract All → Downloads.
```powershell
cd "$HOME\Downloads"
Get-ChildItem -Recurse -Filter manage.py | Select-Object -ExpandProperty FullName
```
Expected: seven paths on this PC, new one ending
`Next-Step-Tech-FYP-v4.2\next-step-tech-fyp-v4.2\backend\manage.py`. Stop.

## 2. Backend setup (existing PostgreSQL nextstep_tech + Ollama phi3 reused)
```powershell
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v4.2\next-step-tech-fyp-v4.2\backend"
copy .env.example .env
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py embed_knowledge
python manage.py check
python manage.py test
```
Expected: Python 3.13.x, new migrations (ai_assistant 0003, users 0004), Seed complete, check clean, tests OK (28 tests).
Note: tests need `ALTER USER nextstep CREATEDB;` once (already done in v3).

## 3. Optional semantic search (recommended, one time)
```powershell
ollama pull nomic-embed-text
python manage.py embed_knowledge
```
Expected: `Embedded 6 article(s), 0 failed`. Without this, AI search uses
keyword fallback and says so. Project works either way.

## 4. Start servers (two windows, keep both open)
Window 1 (backend, `(.venv)` prompt) — Daphne serves HTTP + WebSocket:
```powershell
ollama run phi3 "Say hello in one sentence."
daphne -b 127.0.0.1 -p 8000 config.asgi:application
```
Window 2 (new PowerShell):
```powershell
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v4.2\next-step-tech-fyp-v4.2\frontend"
npm install
npm run dev
```
Open the `Local:` address (5173, or 5174 if old frontend still running).
Do NOT use `runserver` for v4.2 chat — WebSocket needs Daphne.

## 5. Demo logins
- admin@nextstep.tech / Admin123!
- tech@nextstep.tech / Tech123!
- user@nextstep.tech / User123!

## 6. Email (optional real SMTP)
Default console mode: notification emails + reset link print in the backend
terminal; reset link also shows on the Forgot Password page. For real email,
edit `backend\.env` (never share real passwords):
```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-address@example.com
EMAIL_HOST_PASSWORD=your-app-password
EMAIL_USE_TLS=true
```
Restart backend after editing. Users can turn email copies off in Profile.

## 7. Prove it
Work through **BROWSER_TEST_CHECKLIST_V4.md** and mark PASS/FAIL.
Automated API proof (backend running): `python smoke_test_v4.2.py`

## Viva demo order
Home → Services + review → AI Assistant streaming (warm Phi-3 first, ~1 min
structured answer on 8 GB, Stop button) → Ticket + Kanban → Marketplace
proposal/accept → Live Chat two windows (presence/typing/read ticks) →
Appointments → Payments invoice → Admin Analytics/Audit/Users.
Honest limits: demo payments, local Phi-3 timing, semantic search needs the
embedding model pulled, email is console unless SMTP configured, single
local server (in-memory channel layer; Redis only for multi-process prod).

Manual NayaPay: receiving account is set by NAYAPAY_ACCOUNT_NAME / NAYAPAY_ACCOUNT_NUMBER in backend/.env (defaults already configured, number masked here your NayaPay number). Admin verifies transfers on the Payments page.

## Prices (v4.2)
All services are **Rs 1 (PKR 1.00)** for payment testing. Migration
`services 0003` updates existing service prices to 1.00, and `seed_demo`
keeps them at Rs 1. To change a price later: login as Admin → Admin Panel →
Services tab → Edit → set Price (PKR) → Save service. Note: re-running
`seed_demo` resets the 8 seeded services back to Rs 1.
