# How to run Next Step Tech FYP v2.1 — line by line (Windows PowerShell)

For Ghulam Qadir's PC. You already have PostgreSQL (database `nextstep_tech`,
user `nextstep`), Python 3.13, Node, and Ollama with `phi3` pulled from the
v2 setup — v2.1 reuses all of them. It does **not** replace v1 or v2.

**Golden rule: run ONE line at a time. Wait for it to finish. If a line
errors, STOP and copy the exact error — do not run the lines after it.**

## Step 0 — Unzip v2.1 (separate from v1/v2)

1. Download `Next-Step-Tech-FYP-v2.1.zip`.
2. Right-click it → **Extract All** → extract into **Downloads**.
3. You should now have:
   `C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v2.1\next-step-tech-fyp-v2.1\backend`

Check it in PowerShell:
```powershell
cd "$HOME\Downloads"
Get-ChildItem -Recurse -Filter manage.py | Select-Object -ExpandProperty FullName
```
You should see three `manage.py` paths now (v1, v2, v2.1). The v2.1 one ends
with `Next-Step-Tech-FYP-v2.1\next-step-tech-fyp-v2.1\backend\manage.py`.

## Step 1 — Backend setup (Window 1)

```powershell
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v2.1\next-step-tech-fyp-v2.1\backend"
copy .env.example .env
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py check
```

What you should see:
- Prompt starts with `(.venv)`, Python **3.13.x**
- `Successfully installed ...`
- `migrate` applies the two new v2.1 migrations:
  `ai_assistant.0001_initial` and `tickets.0003_ticketattachment` (OK)
- `seed_demo` prints `demo data: 10 tickets, 5 service requests, ...`
  (numbers grow if you already created your own tickets) and
  `Seed complete. Demo logins: ...`
- `System check identified no issues (0 silenced).`

Notes:
- `.env` already points at your existing `nextstep_tech` database. Your v2
  data (including your own account and tickets) is kept; v2.1 only adds
  tables and demo rows. Running `seed_demo` again is safe — no duplicates.
- Optional, any time: `python manage.py check_overdue_tickets` creates
  SLA-overdue notifications (deduped, safe to run repeatedly).

## Step 2 — Start the backend (leave Window 1 open)

```powershell
python manage.py runserver 127.0.0.1:8000
```
Leave it running. It should say
`Starting development server at http://127.0.0.1:8000/`.
A `404` for `GET /` in this window is normal — the website is on port 5173.

## Step 3 — Frontend (open a NEW PowerShell window)

```powershell
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v2.1\next-step-tech-fyp-v2.1\frontend"
npm install
npm run dev
```
Wait for `npm install`, then `npm run dev` should show
`Local: http://127.0.0.1:5173/`. Leave Window 2 open too.
Ignore any npm vulnerability warning — do **not** run `npm audit fix --force`.

## Step 4 — Open the website

Open http://127.0.0.1:5173 and log in. Demo logins:

| Role | Email | Password |
|---|---|---|
| Admin | admin@nextstep.tech | Admin123! |
| Technician | tech@nextstep.tech | Tech123! |
| User | user@nextstep.tech | User123! |

(Extra seeded people: `client2@nextstep.tech` / `User123!`,
`tech2@nextstep.tech` / `Tech123!`. Your own registered account also works.)

Ollama: make sure it is running (`ollama list` should show `phi3:latest`).
If Ollama is off, the AI Assistant still answers from the knowledge base and
labels it "Offline fallback" — nothing breaks.

## Step 5 — v2.1 test checklist

1. **AI Assistant**: ask `My Wi-Fi is slow, what should I check first?`
   Expect a "Thinking…" indicator, then a structured answer
   (Likely cause / Checks to try / When to open a ticket), badge
   **Phi-3 via Ollama**, and Sources listing only the Wi-Fi article
   (not the phishing one). Refresh the page — your chat history is still
   there. Click **Create ticket from this chat** — the ticket form opens
   prefilled.
2. **Navigation**: top bar now has Services / Support / Admin dropdowns
   (Admin only for admin). Shrink the browser window — it becomes a ☰ menu.
3. **Dashboard**: cards match your role (try user, tech and admin logins).
4. **Tickets**: use Search, status/priority/category filters and the sort
   dropdown. Ticket cards show SLA countdowns like "due in 3h 20m".
5. **Ticket detail**: upload a screenshot/PDF/TXT (max 5 MB) under
   **Attachments**, then click it to open/download.
6. **Kanban**: seeded tickets appear in all four columns; move one.
7. **Marketplace / Analytics / Audit** (admin): seeded proposals, charts
   with real numbers, audit rows including attachment uploads.

## Step 6 — Stop and rerun later

- Stop: press `Ctrl+C` in each PowerShell window.
- Rerun: Window 1 → `cd` to `...\next-step-tech-fyp-v2.1\backend`,
  `.\.venv\Scripts\Activate.ps1`, `python manage.py runserver 127.0.0.1:8000`.
  Window 2 → `cd` to `...\next-step-tech-fyp-v2.1\frontend`, `npm run dev`.
  (No need to repeat migrate/seed unless told to.)

## Troubleshooting

- **`cd` path not found / `C:\Users\EURO` not recognized**: the path has a
  space — keep the quotes exactly as shown, and confirm the unzip location
  with the Step 0 check.
- **`Activate.ps1` blocked**: run
  `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, answer `Y`,
  then activate again.
- **PostgreSQL connection error / SQLite warning**: PostgreSQL service is
  not running, or database/user differ from `.env`. Start PostgreSQL and
  check `DB_NAME`/`DB_USER`/`DB_PASSWORD` in `backend\.env`
  (defaults: `nextstep_tech` / `nextstep` / `nextstep123`).
- **Port 8000 or 5173 already in use**: an old v1/v2 server is still
  running in another window — close it with `Ctrl+C` there first.
- **AI badge says Offline fallback**: Ollama is not running or `phi3` is not
  pulled. Run `ollama list`; if empty, `ollama pull phi3`.
- **Attachment upload rejected**: only jpg/png/gif/webp/pdf/txt, max 5 MB.

> Note: on an 8 GB PC a structured Phi-3 answer can take about a minute. Keep OLLAMA_TIMEOUT=120 in backend/.env.
