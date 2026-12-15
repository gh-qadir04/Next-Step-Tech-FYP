# VERIFICATION V2 — Next Step Tech Services Platform (Ollama Phi-3)

Verified 2026-12-14 in this VM: Python 3.12.3, Node 24.22.1, npm 10.9.4,
Ubuntu 24.04. PostgreSQL was NOT present in this VM at the start, so
`postgresql-16` (16.16) was installed with apt, cluster started with
`pg_ctlcluster 16 main start`, and a separate test database was created
so v1 data is untouched:

```sql
CREATE DATABASE nextstep_tech_v2;
CREATE USER nextstep WITH PASSWORD 'nextstep123';
GRANT ALL PRIVILEGES ON DATABASE nextstep_tech_v2 TO nextstep;
GRANT ALL ON SCHEMA public TO nextstep;  -- inside nextstep_tech_v2
```

`backend/.env` for the test set `DB_NAME=nextstep_tech_v2` (the shipped
`.env.example` keeps `DB_NAME=nextstep_tech` for the user's PC; `.env`
itself is NOT in the zip). Django confirmed before migrating:
`DB engine: django.db.backends.postgresql nextstep_tech_v2`,
`OLLAMA http://127.0.0.1:11434 phi3`.

## 1. Backend install, migrations, seed (PostgreSQL)

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
# Django 5.1.4, DRF 3.15.2, SimpleJWT 5.3.1, cors-headers 4.6.0,
# dj-database-url 2.3.0, python-dotenv 1.0.1, psycopg[binary] 3.3.10
.venv/bin/python manage.py makemigrations tickets services core ai_assistant
# core 0002_auditlog, services 0002_proposal, tickets 0002_ticket_sla_due_at
.venv/bin/python manage.py migrate     # all migrations OK
.venv/bin/python manage.py seed_demo   # Seed complete (run twice: idempotent)
.venv/bin/python manage.py check       # System check identified no issues
.venv/bin/python manage.py makemigrations --check --dry-run  # No changes detected
```

## 2. Smoke test v2 — 28/28 PASS against PostgreSQL, Ollama ABSENT

Backend on 127.0.0.1:8000, no Ollama installed in this VM:

```
.venv/bin/python smoke_test_v2.py http://127.0.0.1:8000
[PASS] register user -> 201
[PASS] login returns JWT -> 200
[PASS] list services -> 200, 8 services
[PASS] create ticket + auto-classify -> 201, category=Network
[PASS] admin login -> 200
[PASS] admin sets ticket in_progress -> 200
[PASS] ticket comment -> 201
[PASS] create appointment -> 201
[PASS] double-booking rejected -> 400
[PASS] demo payment completed -> 201, ref=DEMO-0E26416B2EE8
[PASS] general chat room -> 200
[PASS] chat message sent -> 201
[PASS] notifications listed -> 200, 4 notifications
[PASS] knowledge search finds wifi article -> 200, 1 results
[PASS] admin dashboard stats -> 200
[PASS] service request created -> 201
[PASS] ticket has sla_due_at -> 201
[PASS] ai status -> 200, reachable=False, model=phi3
[PASS] ai chat answer + source -> 200, source=fallback-kb
[PASS] ai ticket-suggest -> 200, Network/medium via fallback-classifier
[PASS] marketplace request created -> 201
[PASS] technician login -> 200
[PASS] marketplace open requests -> 200, 4 open
[PASS] proposal created by technician -> 201
[PASS] owner accepts proposal -> 200
[PASS] other proposals rejected on accept -> status=rejected
[PASS] admin analytics -> 200
[PASS] audit log entries -> 200, 8 entries
28 passed, 0 failed: []
```

## 3. Ollama integration path — verified against a MOCK Ollama

**Real Ollama / Phi-3 was NOT run in this VM** (Ollama is not installed
here). The integration was verified against a tiny mock HTTP server in
`/tmp` (not shipped) implementing Ollama's API: `GET /api/tags` returning
`phi3:latest`, `POST /api/generate` asserting `{model: "phi3", stream:
false}` and returning canned text / JSON. Backend restarted with
`OLLAMA_HOST=http://127.0.0.1:11499`:

```
status 200 {'reachable': True, 'model': 'phi3', 'model_available': True,
            'models': ['phi3:latest'], 'detail': 'Phi-3 ready via Ollama.'}
chat 200 source=ollama-phi3, articles=['WiFi is slow — what to check first', ...]
suggest 200 {'category': 'Network', 'priority': 'high', 'steps': [...],
             'source': 'ollama-phi3'}
MOCK_OLLAMA_CHECKS_PASS
```

Then the mock was stopped and fallback re-verified with the backend still
pointing at the dead host:

```
status 200 reachable=False, detail='Ollama not reachable (URLError) — ...'
chat 200 fallback-kb
suggest 200 Network/medium via fallback-classifier
FALLBACK_CHECKS_PASS
```

So: Phi-3 path works when Ollama answers its documented API, and the
project degrades honestly when it does not. The user must install Ollama
and `ollama pull phi3` on their PC for real Phi-3 answers
(README_RUN_FYP_V2.md Step 1).

## 4. Frontend

```
npm install
npm run build   # vite v5.4.21, 116 modules, built in 2.36s, no errors
npm run dev     # curl http://127.0.0.1:5173/ -> HTTP 200, correct <title>
```
New pages are in the production bundle (grep): AI Assistant, Kanban
Board, Marketplace, Analytics, Audit Log, "Suggest with AI".

## What was NOT verified

- Real Ollama + Phi-3 model run (mock only, see section 3).
- Windows PowerShell steps and `ollama pull phi3` on the user's PC
  (this VM is Ubuntu; commands are the documented ones, and the user
  already ran v1's equivalent steps successfully on that PC).
- Live-browser click-through of the React UI (verified via production
  build + serving dev server + smoke-tested API).
