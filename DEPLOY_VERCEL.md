# Deploy Next Step Tech (Vercel frontend + Render backend)

Vercel hosts the React frontend only. Django + PostgreSQL + WebSockets need a backend host (Render below). Ollama Phi-3 cannot run on Vercel/Render free; online AI uses knowledge-base fallback unless you point OLLAMA_HOST to a reachable Ollama server. Local demo keeps real Phi-3.

## 1. Database (Neon, free)
Create a Neon PostgreSQL project, copy its connection string (DATABASE_URL). Never commit it.

## 2. Backend (Render)
New > Blueprint > connect GitHub repo gh-qadir04/Next-Step-Tech-FYP (render.yaml is in repo root after pushing v12).
Set env vars in Render dashboard:
- DATABASE_URL = Neon connection string
- CORS_ALLOWED_ORIGINS = https://YOUR-APP.vercel.app (add after step 3, then redeploy)
- NAYAPAY_ACCOUNT_NUMBER = your number (dashboard only, never in code)
Deploy. Note backend URL, e.g. https://next-step-tech-api.onrender.com
Check https://YOUR-BACKEND/api/health/

## 3. Frontend (Vercel)
Import same GitHub repo. Root Directory: frontend. Framework: Vite.
Environment variables:
- VITE_API_BASE_URL = https://YOUR-BACKEND/api
- VITE_WS_BASE_URL = wss://YOUR-BACKEND
Deploy. Note https://YOUR-APP.vercel.app

## 4. Connect them
Put the Vercel URL into Render CORS_ALLOWED_ORIGINS, redeploy backend.
Open Vercel site, login with demo accounts, test tickets/chat/payments.

Notes: Render free sleeps when idle (first load slow). Uploaded media on Render free is temporary. Seed runs on build; demo accounts are created.
