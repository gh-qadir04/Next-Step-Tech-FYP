# HOW TO RUN THE FYP V2 — LINE BY LINE (Ollama Phi-3 edition)

**Project:** Next Step Tech Services Platform v2
**Author:** Ghulam Qadir, Roll No. S23BDOCS1M01212
**Supervisor:** Mr. Muhammad Akmal

Run commands **one line at a time**, in order. Do not paste everything
together. If any line gives an error, **stop there** and paste the exact
error. Do not continue to the next line.

New in v2: **AI Assistant (Ollama Phi-3)**, Suggest with AI on tickets,
**Kanban board**, **Marketplace proposals**, **Analytics**, **SLA badges**,
**Audit log**. Everything from v1 still works.

You need **two PowerShell windows** at the end:
- Window 1 = Backend (Django, port 8000) — keep open
- Window 2 = Frontend (React, port 5173) — keep open

---

## STEP 0 — CHECK WHAT IS INSTALLED

```powershell
python --version
py -0p
node --version
npm --version
psql --version
ollama --version
```

Expected: Python 3.13 in the `py -0p` list (we use 3.13 — tested path),
Node 20+, PostgreSQL 12+. `ollama --version` may fail if Ollama is not
installed yet — that is Step 1. The project still runs without Ollama
(AI falls back to the knowledge base), but install it for real Phi-3.

---

## STEP 1 — OLLAMA + PHI-3 (local AI)

1. Download Ollama for Windows: https://ollama.com/download/windows
2. Run the installer. Ollama then runs in the background (system tray).
3. Open a new PowerShell and run one line at a time:

```powershell
ollama --version
ollama pull phi3
ollama list
```

`ollama pull phi3` downloads the Phi-3 model (about 2.3 GB). Wait for it
to finish. `ollama list` must show a `phi3` row.

4. Check the Ollama server answers:

```powershell
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

Expected: a list including `phi3`. If this fails, Ollama is not running —
start the Ollama app from the Start menu and repeat this line.
You can still continue without Ollama; AI answers will say
"Offline fallback — knowledge base" instead of "Phi-3 via Ollama".

Optional quick Phi-3 test (Ctrl+C or `/bye` to exit):

```powershell
ollama run phi3
```

---

## STEP 2 — POSTGRESQL DATABASE

If you already ran v1, database `nextstep_tech` and user `nextstep`
already exist — "already exists" errors below are fine, continue.

```powershell
psql -h localhost -U postgres
```
Type your PostgreSQL superuser password (it will not show). Then SQL,
one line at a time:

```sql
CREATE DATABASE nextstep_tech;
CREATE USER nextstep WITH PASSWORD 'nextstep123';
GRANT ALL PRIVILEGES ON DATABASE nextstep_tech TO nextstep;
\c nextstep_tech
GRANT ALL ON SCHEMA public TO nextstep;
\q
```

Check:
```powershell
psql -h localhost -U nextstep -d nextstep_tech -c "SELECT version();"
```
Password: `nextstep123`. Expected: one PostgreSQL version row.

Ubuntu/macOS equivalents:
```bash
sudo -u postgres psql -c "CREATE DATABASE nextstep_tech;"
sudo -u postgres psql -c "CREATE USER nextstep WITH PASSWORD 'nextstep123';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE nextstep_tech TO nextstep;"
sudo -u postgres psql -d nextstep_tech -c "GRANT ALL ON SCHEMA public TO nextstep;"
# macOS: brew install postgresql@16 && brew services start postgresql@16, then the same psql lines without sudo
# Ollama Ubuntu/macOS: install from https://ollama.com/download, then: ollama pull phi3
```

---

## STEP 3 — UNZIP V2

1. Unzip `Next-Step-Tech-FYP-v2-Ollama-Phi3.zip` into Downloads.
2. You get a `next-step-tech-fyp-v2` folder (path may be nested once,
   depending how you extract — check with `ls`).
3. Open PowerShell and go there. **Quotes are required** because
   `EURO COMPUTERS` has a space. Change the path to yours:

```powershell
cd "$HOME\Downloads\next-step-tech-fyp-v2"
ls
```

Expected: `backend`, `frontend`, `README.md`, `CHANGELOG_V2.md`.
If you see another `next-step-tech-fyp-v2` folder inside, `cd` into it
and `ls` again until you see `backend` and `frontend`.

---

## STEP 4 — BACKEND (Window 1)

One line at a time:

```powershell
cd backend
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

Notes:
- Prompt must show `(.venv)` after activation; `python --version` must
  say Python 3.13.x. The activate line starts with `.\` — required.
- Execution-policy error? Run
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then
  repeat the activate line.
- `.env` already contains `OLLAMA_HOST=http://127.0.0.1:11434`,
  `OLLAMA_MODEL=phi3`, `OLLAMA_TIMEOUT=30`. Only edit it if your
  database password is not `nextstep123`.
- `migrate` lines end with `OK`; `seed_demo` ends with `Seed complete.`;
  `check` says `System check identified no issues`.
- Last line must show `Starting development server at http://127.0.0.1:8000/`.
  **Leave Window 1 open.** Stop later with Ctrl+C.

Ubuntu/macOS: `cp .env.example .env`, `python3 -m venv .venv`,
`source .venv/bin/activate`, then the same pip/migrate/seed/runserver lines.

---

## STEP 5 — FRONTEND (Window 2)

Open a **second** PowerShell window. Window 1 stays running.

```powershell
cd "$HOME\Downloads\next-step-tech-fyp-v2\frontend"
npm install
npm run dev
```

Expected: `VITE ready` and `Local: http://localhost:5173/`.
Leave Window 2 open. Open http://localhost:5173 in your browser.

---

## STEP 6 — DEMO LOGINS

| Role | Email | Password |
|---|---|---|
| Admin | admin@nextstep.tech | Admin123! |
| Technician | tech@nextstep.tech | Tech123! |
| User | user@nextstep.tech | User123! |

---

## STEP 7 — V2 TEST WALKTHROUGH

1. Log in as **user**. Open **AI Assistant**. The badge should say
   "Phi-3 ready via Ollama" (or offline fallback if Ollama is off).
2. Ask: `My WiFi is slow, what should I check first?`
   Answer badge must say **Phi-3 via Ollama** (or honestly say fallback).
3. Stop Ollama (tray icon → Quit) and ask again. Answer must still come,
   labelled **Offline fallback — knowledge base**. Start Ollama again.
4. Open **Tickets**, type title `Office Wi-Fi keeps dropping`, click
   **Suggest with AI (Phi-3)**. Category/priority/steps appear; priority
   fills in. Create the ticket. Check the **SLA due** time on the card.
5. Open **Kanban**. Drag your ticket from Open to In Progress
   (or use the → buttons). Refresh — it stays in the new column.
6. Log in as **technician** (`tech@nextstep.tech`). Open **Marketplace**,
   submit a proposal (price + days + message) on an open request.
7. Log in as **user**. Open **Marketplace**, **Accept** the proposal.
   Other proposals become rejected; the request leaves the open list.
8. Log in as **admin**. Open **Analytics** — bars for tickets by
   status/priority/category, revenue, last 7 days must show real numbers.
9. Open **Audit** (admin) — your ticket/proposal/payment actions are listed.
10. V1 regression: Services (8), Appointment + double-booking rejected,
    demo Payment `4242 4242 4242 4242`, Chat message, Knowledge search `wifi`.

Payments are demo only — no real money, no card stored.

---

## STEP 8 — RUN AGAIN NEXT TIME

Window 1:
```powershell
cd "$HOME\Downloads\next-step-tech-fyp-v2\backend"
.\.venv\Scripts\Activate.ps1
python manage.py runserver 127.0.0.1:8000
```
Window 2:
```powershell
cd "$HOME\Downloads\next-step-tech-fyp-v2\frontend"
npm run dev
```
Make sure Ollama is running for Phi-3, then open http://localhost:5173.
No need to repeat install/migrate/seed unless code or models change.

---

## TROUBLESHOOTING — STOP AT THE FIRST ERROR

| Error | Meaning | Fix |
|---|---|---|
| `ollama is not recognized` | Ollama not installed / PATH | Install from ollama.com, reopen PowerShell |
| AI badge says offline fallback | Ollama app not running or phi3 not pulled | Start Ollama, run `ollama pull phi3`, check `Invoke-RestMethod http://127.0.0.1:11434/api/tags` |
| AI answer is slow | Phi-3 running on CPU | Normal first answer; wait, or raise `OLLAMA_TIMEOUT` in `backend\.env` |
| `cd ... does not exist` | Wrong unzip path | `cd "$HOME\Downloads"`, `ls`, use the exact folder name, keep quotes |
| `connection refused` on migrate | PostgreSQL not running | Start PostgreSQL service, repeat migrate |
| `password authentication failed` | `.env` password mismatch | `.env` DB_PASSWORD must be `nextstep123` (Step 2) |
| `No module named django` | venv not active | Activate `.\.venv\Scripts\Activate.ps1`, prompt shows `(.venv)` |
| Execution policy error | PowerShell blocks scripts | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, activate again |
| Port 8000 / 5173 in use | Server already running | Use the running one, or Ctrl+C the old window |
| Blank page / no services | Backend not running | Window 1 must show `Starting development server at http://127.0.0.1:8000/` |
| Login fails | Demo data missing | In Window 1 venv: `python manage.py seed_demo` |
| Marketplace empty | No open requests | Create a service request from a service page, or re-run `seed_demo` |
| Analytics/Audit 403 | Not admin | Log in as admin@nextstep.tech |

If stuck, paste back: (1) exact line you ran, (2) exact error,
(3) step number. Do not paste your PostgreSQL superuser password.
