# Verification v3.1 — Highest Professional Polish

Date: 2026-12-14. Frontend-only change; backend byte-identical to v3.0
(verified: `diff -rq` of backend trees, excluding .venv/__pycache__/.env/
media/db.sqlite3, produced no differences), so backend tests were not
re-run for v3.1. v3.0 verification stands: 15/15 Django tests and 44/44
smoke tests against PostgreSQL, mock Ollama structured chat.

## Actually run for v3.1
- `npm install` OK; `npm run build` PASS (128 modules, CSS 16.58 kB,
  JS 309.83 kB).
- Vite dev server served HTTP 200 (test port, stopped afterwards).
- Grep frontend src + index.html: roll number and supervisor name ABSENT.
- Grep built bundle (dist): roll number and supervisor name ABSENT.
- Grep built bundle, all present: "Phi-3 via Ollama", "Offline fallback",
  "Ctrl K", "Global search", "Notifications", "Clear history",
  "Deactivate user", "Cancel appointment", "Status timeline",
  "Skip to content", "IT Service Management Platform".
- Grep source: no `window.confirm` remains.
- CSS audit: 8 media-query blocks (1024/860/768/640/480 breakpoints plus
  print), overflow-x safeguards retained, sticky nav/table headers.

## Caveats / not tested
- No live-browser click-through or real-phone test in the VM;
  responsiveness CSS-audited, first real check is on Qadir's PC.
- Real Phi-3 not run in VM; confirmed on Qadir's PC under v2.1/v2.2/v3
  (structured answer about a minute on 8 GB, OLLAMA_TIMEOUT=120, warm
  the model before demo). AI code unchanged in v3.1.
- Windows PowerShell steps not executed in VM; same proven pattern.
- Global search fetches up to 100 services/articles/tickets client-side;
  fine for FYP demo data, not a server-side search engine.
