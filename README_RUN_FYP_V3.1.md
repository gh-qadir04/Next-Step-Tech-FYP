# Next Step Tech v3.1 Professional — Run Guide (Windows, line by line)

Author: Ghulam Qadir (S23BDOCS1M01212), BS Computer Science,
The Islamia University of Bahawalpur. Supervisor: Mr. Muhammad Akmal.

Run commands **one line at a time**. Stop at the first error and note it.
PostgreSQL is the primary database. Ollama Phi-3 is optional — without it
the AI Assistant uses the labelled knowledge-base fallback.

## 1. Unzip

Download `Next-Step-Tech-FYP-v3.1.zip`, right-click → Extract All → into
Downloads. Keep it separate from v1/v2/v2.1/v2.2/v3. Stop old backend/frontend
windows with Ctrl+C first so ports 8000/5173 are free.

Check the exact path:

```powershell
cd "$HOME\Downloads"
Get-ChildItem -Recurse -Filter manage.py | Select-Object -ExpandProperty FullName
```

You should see six `manage.py` paths; the new one ends with
`Next-Step-Tech-FYP-v3.1\next-step-tech-fyp-v3.1\backend\manage.py`.

## 2. Backend (PowerShell window 1)

```powershell
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v3.1\next-step-tech-fyp-v3.1\backend"
copy .env.example .env
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py check
```

Expected: `(.venv)` prompt, Python 3.13.x, new v3 tables applied,
`Seed complete.`, `System check identified no issues (0 silenced).`
This reuses your existing `nextstep_tech` PostgreSQL database and Ollama
`phi3` model. `.env` already has `OLLAMA_TIMEOUT=120`.

Optional automated tests:

```powershell
python manage.py test
```

Warm up Phi-3, then start the backend and leave the window open:

```powershell
ollama run phi3 "Say hello in one sentence."
python manage.py runserver 127.0.0.1:8000
```

## 3. Frontend (PowerShell window 2)

```powershell
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v3.1\next-step-tech-fyp-v3.1\frontend"
npm install
npm run dev
```

Open the `Local:` address it prints, ideally http://127.0.0.1:5173/.
Ignore npm vulnerability warnings — do not run `npm audit fix --force`.

## 4. Demo logins

- Admin: `admin@nextstep.tech` / `Admin123!`
- Technician: `tech@nextstep.tech` / `Tech123!`
- User: `user@nextstep.tech` / `User123!`

## 5. Viva demo order (suggested)

1. Home + Services — classic responsive layout; resize to phone width.
   Show global search with Ctrl+K, notification bell, active menu.
2. Register/login; Profile — edit phone, change password; show Forgot
   password (reset link prints in the backend terminal in development).
3. AI Assistant — ask "My Wi-Fi is slow, what should I check first?";
   point out the green **Phi-3 via Ollama** badge, structured answer,
   source, Helpful feedback, Create ticket / Chat with technician.
4. Tickets — Suggest with AI, create ticket, search/filter chips + pagination,
   status timeline on ticket detail, attachment,
   SLA countdown. Admin assigns; technician adds an internal note
   (customer cannot see it), resolves; customer rates 1–5.
5. Kanban — move a ticket. Marketplace — technician proposal, customer
   accepts.
6. Appointments — book, reschedule (booked slot is rejected), cancel.
7. Payments — demo checkout, filter by status, open/print invoice.
8. Live Chat — user message gets a labelled System acknowledgement;
   technician (second/incognito window) sees unread count and replies.
9. Admin — user search/activate-deactivate (last-admin guard), knowledge
   article create/edit/delete, Analytics + CSV, Audit filters + CSV.
10. Tests — `python manage.py test` (15 tests) and CI workflow file.

## 6. Honest limits (say these plainly)

- Payments are **demo only**: no real card is charged or stored.
- Live Chat uses REST polling every 5 seconds, not WebSockets.
- Phi-3 runs locally via Ollama; on an 8 GB PC a structured answer can
  take about a minute. Warm the model before the demo. Without Ollama,
  answers come from the knowledge base and are labelled as fallback.
- Password-reset email uses Django's console backend in development
  (link printed in the backend terminal); production needs real SMTP.
- Rate limits: login 30/min, password reset 10/min, AI 60/min per client.
- Optional Docker Compose is included, but the local Windows run above is
  the primary, tested path.
