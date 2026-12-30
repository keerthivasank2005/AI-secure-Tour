# Deployment Guide — AI-SecureTour (Free-Tier Friendly)

> **Disclaimer:** AI-SecureTour is an academic prototype. Never connect demo or test deployments to real emergency services.

## 1. Environment Variables (Never Commit `.env`)

### Backend (`backend/.env`)
```env
ENVIRONMENT=production
DEBUG=false
STORAGE_MODE=supabase
AUTH_MODE=supabase

SUPABASE_URL=https://YOUR_PROJECT_ID.supabase.co
SUPABASE_PUBLISHABLE_KEY=<your-publishable-key>
SUPABASE_SECRET_KEY=<your-server-only-secret-key>

CORS_ORIGINS=["https://your-dashboard-domain.example"]
HONEYTOKEN_SECRET_HEADER=X-Internal-Debug-Key
HONEYTOKEN_SECRET_VALUE=<random-value>
```

### Dashboard (`frontend_react/.env`)
```env
VITE_SUPABASE_URL=https://YOUR_PROJECT_ID.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=<your-publishable-key>
```

## 2. Database Setup (Supabase Hosted Project)
1. Run the **read-only audit queries** in the Supabase SQL Editor to verify existing tables, PostGIS version, and `backend_records` row counts.
2. Review [`database/migrations/20261227000100_m1_typed_schema_and_rls.sql`](../database/migrations/20261227000100_m1_typed_schema_and_rls.sql).
3. Link and push only after explicit approval:
   ```powershell
   npx supabase link --project-ref YOUR_PROJECT_ID
   npx supabase db push
   ```
   *(Never run `db reset` or `DROP TABLE` on the hosted database.)*

## 3. Backend (FastAPI)
```powershell
cd backend
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
```
- Health check: `GET /health`
- OpenAPI docs: `GET /docs`
- Note: ML libraries (`requirements-ml.txt`) are **optional** and not required to boot the API or handle SOS.

## 4. Tests & Verification
```powershell
# Full backend pytest suite (112 tests verified on m7/m8)
.\.venv\Scripts\python.exe -m pytest backend/tests/ -q --tb=short

# Safe local-only security simulation (requires local server running)
.\.venv\Scripts\python.exe backend/scripts/simulate_local_security.py http://127.0.0.1:8000

# Optional k6 load test (requires k6 installed + local/dev server + dev JWT)
k6 run -e BASE_URL=http://127.0.0.1:8000 -e BEARER_TOKEN=<dev_token> tests/load/k6_sos_load.js
```
