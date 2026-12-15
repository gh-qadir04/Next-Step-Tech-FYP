# Verification — v2.2 (2026-12-14, Muse VM)

Scope: frontend styling/text cleanup only. Backend folder is byte-identical
to v2.1 (`diff -rq` clean); 16 frontend files changed (index.css, App.jsx
and 14 pages).

## Actually run
- `npm install` OK (91 packages); `npm run build` PASS — 118 modules,
  CSS 9.69 kB, JS 281.41 kB.
- Vite dev server served HTTP 200 (test port 5199, stopped afterwards).
- Removed-text grep over source + built bundle: "How it works",
  "Runs locally: install Ollama", "Messages refresh automatically",
  "Accepting one proposal rejects", "Platform totals, SLA health",
  "IT services, solved", "Guides and answers to common",
  "Recent recorded actions", "Staff can move any ticket" — all gone.
- Kept-label grep: "Phi-3 via Ollama", "Offline fallback", "Demo only",
  "Demo accounts", "Create ticket from this chat", "Clear history",
  "Suggest with AI" — all present.
- CSS audit: 5 media queries (1024/860/768/640/480 px);
  `overflow-x: hidden` on html/body; grids use
  `minmax(min(300px, 100%), 1fr)`; Kanban 4→2→1 columns; chat layout
  stacks at 768 px; tables inside `.table-wrap` (overflow-x auto);
  buttons/menu items min-height 40–44 px; no gradients.
- Backend: fresh venv from requirements.txt, `python manage.py check`
  with a throwaway SQLite DATABASE_URL override (PostgreSQL data
  untouched): "System check identified no issues (0 silenced)."
- Zip checked clean: no node_modules/.venv/__pycache__/dist/db.sqlite3/
  media/exact backend/.env; `.env.example` kept with OLLAMA_TIMEOUT=120.

## Caveats (honest)
- No live-browser or real-phone test in the VM; responsiveness is
  CSS-audited, not device-tested. Qadir should resize the browser / try a
  phone after unzipping.
- Real Phi-3 was confirmed on Qadir's PC under v2.1 (green
  "Phi-3 via Ollama" badge, structured answer); v2.2 does not change the
  AI code, but the first v2.2 run is still on his PC.
- Windows PowerShell steps not executed in the VM (same proven commands
  as v2.1, py -3.13 path).
