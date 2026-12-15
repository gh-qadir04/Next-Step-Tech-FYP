# Run Next Step Tech v6 — line by line (Windows PowerShell)

One block at a time. Stop at the first error and paste the exact error.
Paste blocks into PowerShell, then paste the output back.

## 1. Extract + check paths
Download `Next-Step-Tech-FYP-v6.zip`, right-click → Extract All → Downloads.
```powershell
cd "$HOME\Downloads"
Get-ChildItem -Recurse -Filter manage.py | Select-Object -ExpandProperty FullName
```
Expected: nine paths on this PC, new one ending
`Next-Step-Tech-FYP-v6\next-step-tech-fyp-v6\backend\manage.py`. Stop.

## 2. Backend setup (existing PostgreSQL nextstep_tech + Ollama reused)
```powershell
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v6\next-step-tech-fyp-v6\backend"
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
Expected: Python 3.13.x, migration `payments 0003_nayapay_only`, Seed complete,
embedded articles, check clean, tests OK.
Note: tests need `ALTER USER nextstep CREATEDB;` once (already done in v3).

## 3. Start servers (two windows, keep both open)
Window 1 (backend, `(.venv)` prompt) — Daphne serves HTTP + WebSocket:
```powershell
ollama run phi3 "Say hello in one sentence."
daphne -b 127.0.0.1 -p 8000 config.asgi:application
```
Window 2 (new PowerShell):
```powershell
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v6\next-step-tech-fyp-v6\frontend"
npm install
npm run dev
```
Open the `Local:` address (usually http://127.0.0.1:5173).

## 4. What to check in v6
- Home: hero, stats, popular services (Rs 1), how it works, why choose us,
  latest reviews, FAQ, contact CTA.
- Footer links: About, FAQ, Privacy, Terms, Contact all open.
- Payments: **NayaPay transfer only** (no demo/card checkout). Send Rs 1,
  submit transaction ID, status Pending verification; admin approves.
- Login: demo role buttons fill the form; no credentials displayed.

## Honest limits
Payment is manual NayaPay verification (no automatic gateway); local Phi-3
structured answer about 1 minute on 8 GB (warm it first); semantic search
needs `ollama pull nomic-embed-text` (keyword fallback otherwise); email is
console unless SMTP is configured.
