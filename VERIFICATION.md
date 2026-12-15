# VERIFICATION — Next Step Tech Services Platform (FYP)

Verified by building and running the project on 2026-11-24 in this VM
(Python 3.12.3, Node 24.22.1, npm 10.9.4, Ubuntu 24.04 noble).

## Database used for the verified run: PostgreSQL ✅

PostgreSQL 16.15 was installed in this VM (`apt-get install postgresql`),
started with `pg_ctlcluster 16 main start`, and the project database was
created exactly as START_HERE.md documents:

```
CREATE DATABASE nextstep_tech;
CREATE USER nextstep WITH PASSWORD 'nextstep123';
GRANT ALL PRIVILEGES ON DATABASE nextstep_tech TO nextstep;
GRANT ALL ON SCHEMA public TO nextstep;   -- inside nextstep_tech
```

Django confirmed the live engine before migrating:
`DB engine: django.db.backends.postgresql`, `DB name: nextstep_tech`
(no SQLite fallback warning appeared). Row counts read back from Postgres
after the smoke test: users 4, services 8, tickets 3, payments 2.

Notes on getting Postgres in this VM (honest record): `apt-get update`
hung for ~30 min on the default mirror (`mirror.cogentco.com`) and on the
NodeSource repo. Fixed by pointing apt at `azure.archive.ubuntu.com` only
and temporarily disabling the NodeSource source; `apt-get update` then
finished in ~8 s. These were VM-only apt changes, not project changes.

An earlier smoke-test run (16/16 passing) was done against the SQLite
emergency fallback while PostgreSQL was still being installed; the final
verified run below is against PostgreSQL.

## 1. Backend install, migrations, seed (PostgreSQL)

```
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements.txt
# -> Successfully installed Django-5.1.4 djangorestframework-3.15.2
#    djangorestframework-simplejwt-5.3.1 django-cors-headers-4.6.0
#    dj-database-url-2.3.0 python-dotenv-1.0.1 psycopg-3.2.1 psycopg-binary-3.2.1
.venv/bin/python manage.py makemigrations users services tickets appointments \
    payments knowledgebase chat notifications core
# -> 0001_initial.py created for all 9 apps
.venv/bin/python manage.py migrate
# -> all migrations OK (users, services, tickets, appointments, payments,
#    knowledgebase, chat, notifications, core + auth/admin/contenttypes/sessions)
.venv/bin/python manage.py seed_demo
# -> user: admin@nextstep.tech (created); tech@nextstep.tech (created);
#    user@nextstep.tech (created); "Seed complete."
.venv/bin/python manage.py check
# -> System check identified no issues (0 silenced).
.venv/bin/python manage.py makemigrations   # bare, after shipping migrations
# -> No changes detected (correct: migrations are shipped in the repo)
```

Note: bare `makemigrations` on a tree with no migrations package yet detects
nothing (Django only scans apps that already have a migrations module). That
is why the migration files are committed in the project — a fresh checkout
only needs `migrate`, and bare `makemigrations` works for later model changes.

## 2. Smoke test — 16/16 PASS (against PostgreSQL)

```
.venv/bin/python manage.py runserver 127.0.0.1:8000
.venv/bin/python smoke_test.py http://127.0.0.1:8000
```

```
[PASS] register user -> 201
[PASS] login returns JWT -> 200
[PASS] list services -> 200, 8 services
[PASS] create ticket + auto-classify -> 201, category=Network
[PASS] admin login -> 200
[PASS] admin sets ticket in_progress -> 200
[PASS] ticket comment -> 201
[PASS] create appointment -> 201
[PASS] double-booking rejected -> 400
[PASS] demo payment completed -> 201, ref=DEMO-D28ED3169B6D
[PASS] general chat room -> 200
[PASS] chat message sent -> 201
[PASS] notifications listed -> 200, 4 notifications
[PASS] knowledge search finds wifi article -> 200, 1 results
[PASS] admin dashboard stats -> 200
[PASS] service request created -> 201
16 passed, 0 failed: []
```

Bugs found and fixed during verification (all fixed, re-tested):
- Classifier checked generic "down/outage" before Network keywords, so a
  Wi-Fi ticket classified as Support — rules reordered (specific first).
- Ticket comments and chat messages returned 400 because the serializer
  required the parent id — views now inject `ticket`/`room` into the data.
- Chat POSTs to `/api/chat/rooms/general` (no trailing slash) hit Django's
  APPEND_SLASH redirect → 500 on POST; smoke test and frontend now use
  trailing slashes.
- Knowledge article used "Wi-Fi" (hyphen), so `?q=wifi` found nothing —
  seed text changed to "WiFi".

## 3. Frontend build + dev server

```
cd frontend
npm install        # OK
npm run build      # vite v5.4.21 — "✓ built in 2.13s", 111 modules, no errors
npm run dev        # VITE ready; curl http://127.0.0.1:5173/ -> HTTP 200
                   # <title>Next Step Tech — IT Service Management Platform</title>
```

Note: Vite's default `localhost` binding resolves to IPv6 `[::1]` only in
this VM, so `127.0.0.1:5173` initially failed. `vite.config.js` now sets
`host: "127.0.0.1"` explicitly; `run_frontend.sh` also passes `--host`.

## 4. Other checks

- `python -m compileall` over all backend code: OK, no missing imports.
- `grep -ri "TODO|FIXME|placeholder"` over backend code: none.
- Django admin: `curl /admin/` → HTTP 302 (redirect to login, as expected).
- `seed_demo` run twice: second run reports all users "exists" (idempotent).
- `bash -n` on run_backend.sh / run_frontend.sh / run_all.sh: OK.
- `.env` (from `.env.example`) present in backend for local runs; `.env`
  itself is gitignored.

## What was NOT verified

- The Windows `.bat` scripts and macOS Postgres steps were not executed here
  (this VM is Ubuntu); the commands are the standard documented ones.
- No real browser click-through of the React UI was done (no live-browser
  tool in this session); the UI was verified by a successful production
  build, a serving dev server, and the API it calls (smoke-tested above).
