# Run Next Step Tech FYP v2.2 — line by line (Windows PowerShell)

Run one line at a time. Stop at the first error and note it exactly.
v2.2 is a frontend styling/responsive cleanup of v2.1: same backend, same
database, same demo logins. Keep v1, v2 and v2.1 folders untouched.

Demo logins: `admin@nextstep.tech` / `Admin123!`,
`tech@nextstep.tech` / `Tech123!`, `user@nextstep.tech` / `User123!`

## 1. Unzip and find the project

Download `Next-Step-Tech-FYP-v2.2.zip`, right-click → Extract All → into
Downloads (separate from v1/v2/v2.1). Then:

```powershell
cd "$HOME\Downloads"
Get-ChildItem -Recurse -Filter manage.py | Select-Object -ExpandProperty FullName
```

You should see four `manage.py` paths; the new one ends with
`Next-Step-Tech-FYP-v2.2\next-step-tech-fyp-v2.2\backend\manage.py`.
Stop any old backend/frontend windows with Ctrl+C before starting v2.2,
so ports 8000 and 5173 are free.

## 2. Backend (first PowerShell window)

```powershell
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v2.2\next-step-tech-fyp-v2.2\backend"
copy .env.example .env
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

Expected: `(.venv)` prompt, Python 3.13.x, `Seed complete.`,
`System check identified no issues (0 silenced).`, then the server line.
Leave this window open. This reuses your existing `nextstep_tech`
PostgreSQL database; no new tables in v2.2.

Note: `.env` already has `OLLAMA_TIMEOUT=120`. On your 8 GB PC a
structured Phi-3 answer takes about a minute — warm the model up before a
demo: `ollama run phi3 "Say hello in one sentence."`

## 3. Frontend (second PowerShell window)

```powershell
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v2.2\next-step-tech-fyp-v2.2\frontend"
npm install
npm run dev
```

Wait for `Local: http://127.0.0.1:5173/` and leave the window open.
Ignore npm vulnerability warnings; do not run `npm audit fix --force`.
If Vite says port 5173 is in use and picks 5174, an old frontend is still
running — either stop it, or just use the 5174 address it prints.

## 4. Open and test

Open http://127.0.0.1:5173 and log in. Check:
- Simple navy/white styling, shorter text on Home and AI Assistant.
- Resize the browser narrow (or use a phone): hamburger menu appears,
  cards/Kanban stack, nothing scrolls sideways.
- AI Assistant badge still says **Phi-3 via Ollama** (green) or
  **Offline fallback** (yellow) honestly.
