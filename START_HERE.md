> **V2:** use **README_RUN_FYP_V2.md** instead (Ollama Phi-3, Kanban, Marketplace, Analytics). This file is the v1 guide, kept for reference.

# START HERE — Next Step Tech Services Platform (FYP)

**Author:** Ghulam Qadir, Roll No S23BDOCS1M01212, BS Computer Science,
Session 2023–2027, The Islamia University of Bahawalpur.
**Supervisor:** Mr. Muhammad Akmal.

A full IT Service Management platform: service catalog, service requests,
support tickets (with automatic keyword classification), appointment booking,
demo payments, live chat support, knowledge base, notifications, admin
dashboard, contact form and reviews.

---

## Step 0 — Prerequisites

- **Python 3.11+** (`python --version`)
- **Node.js 20+** (`node --version`)
- **PostgreSQL 12+** — **the project will NOT run without PostgreSQL installed
  and the database created.** This is by design (per the SRS, PostgreSQL 12+
  is the preferred database). If PostgreSQL is genuinely unreachable, the
  backend prints a loud warning and falls back to a local SQLite file for a
  demo only — that is an emergency fallback, not the normal path.

---

## Step 1 — Install & create PostgreSQL

### Windows
1. Download the installer from https://www.postgresql.org/download/windows/
   and run it (remember the `postgres` superuser password you set).
2. Open **SQL Shell (psql)** from the Start menu and press Enter through the
   prompts (Server `localhost`, Database `postgres`, Port `5432`, Username
   `postgres`), then enter the superuser password. Run:
   ```sql
   CREATE DATABASE nextstep_tech;
   CREATE USER nextstep WITH PASSWORD 'nextstep123';
   GRANT ALL PRIVILEGES ON DATABASE nextstep_tech TO nextstep;
   ```
   (If your PostgreSQL is 15+, also run:
   `GRANT ALL ON SCHEMA public TO nextstep;` while connected to `nextstep_tech`.)

### Ubuntu / Debian
```bash
sudo apt update && sudo apt install -y postgresql postgresql-contrib
sudo -u postgres psql -c "CREATE DATABASE nextstep_tech;"
sudo -u postgres psql -c "CREATE USER nextstep WITH PASSWORD 'nextstep123';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE nextstep_tech TO nextstep;"
sudo -u postgres psql -d nextstep_tech -c "GRANT ALL ON SCHEMA public TO nextstep;"
```

### macOS (Homebrew)
```bash
brew install postgresql@16
brew services start postgresql@16
createdb nextstep_tech
psql -d postgres -c "CREATE USER nextstep WITH PASSWORD 'nextstep123';"
psql -d postgres -c "GRANT ALL PRIVILEGES ON DATABASE nextstep_tech TO nextstep;"
psql -d nextstep_tech -c "GRANT ALL ON SCHEMA public TO nextstep;"
```

Verify the connection works:
```bash
psql -h localhost -U nextstep -d nextstep_tech -c "SELECT version();"
```

---

## Step 2 — Backend (Django, port 8000)

```bash
cd backend
cp .env.example .env        # edit DB_PASSWORD if you chose a different one
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py seed_demo   # demo users, 8 services, 6 articles, samples
python manage.py runserver 127.0.0.1:8000
```

Django admin is at http://127.0.0.1:8000/admin/ (log in with the admin account).

## Step 3 — Frontend (React + Vite, port 5173)

In a **second terminal**:
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. API calls are proxied to the Django backend
(`vite.config.js`: `/api` → `http://127.0.0.1:8000`).

**One-command alternative:** from the project root run `./run_all.sh`
(Windows: `run_all.bat`) — it starts both servers.

---

## Step 4 — Demo logins

| Role | Email | Password |
|---|---|---|
| Admin | admin@nextstep.tech | Admin123! |
| Technician | tech@nextstep.tech | Tech123! |
| User (client) | user@nextstep.tech | User123! |

## Step 5 — Demo walkthrough (viva script)

1. **Register** a new account (or log in as `user@nextstep.tech`).
2. **Services** → open *Managed IT Support* → submit a service request.
3. **Tickets** → create a ticket: *"Office Wi-Fi keeps dropping"* — note the
   auto-category **Network** assigned by the keyword classifier.
4. Log in as **admin** → **Tickets** → open the ticket → assign it to
   technician Bilal Ahmed (status becomes *In Progress*).
5. Log in as **technician** → open the ticket → mark it **Resolved**.
6. **Payments** → pay for *Managed IT Support* with the demo card
   `4242 4242 4242 4242` → payment recorded as completed, reference `DEMO-…`.
7. **Appointments** → book a slot with a consultant (double-booking the same
   consultant/date/slot is rejected — try it).
8. **Chat** → open General Support, send a message (refreshes every 5 s).
9. **Admin** → Dashboard shows real counts, tickets by status/priority and
   revenue; Admin panel manages users, services, tickets, contact messages.
10. **Knowledge Base** → search `wifi`.

## Troubleshooting

- `connection refused` / `FATAL: password authentication failed` → PostgreSQL
  is not running, or the `.env` password does not match the user you created.
  Re-check Step 1 and `backend/.env`.
- `relation "users_user" does not exist` → you forgot `python manage.py migrate`.
- Frontend shows a blank page / API 404 → the backend is not running on 8000.
- `npm run build` fails → delete `frontend/node_modules` and run `npm install` again.
- Port 5173 busy → `npm run dev -- --port 5174` (update nothing else; the
  proxy still works).
