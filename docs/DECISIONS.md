# Architecture & Engineering Decisions — AI-SecureTour

## DEC-001: Upgrade in place + retire legacy `frontend/`
- **Decision:** Keep and upgrade existing `backend/`, `aisecuretour_mobile/` (later `git mv` to `mobile/`), and `frontend_react/` (later `git mv` to `dashboard/`). Retire legacy vanilla HTML/JS + Capacitor `frontend/`.
- **Status:** Legacy `frontend/` retired in S0 (`300bd23`); folder renames held until local uncommitted WIP is committed/stashed.

## DEC-002: Procrastinate (Postgres-backed) instead of Redis + Dramatiq
- **Decision:** Use Procrastinate backed by Supabase PostgreSQL for background jobs, check-in timers, and escalations.
- **Reason:** Free-tier constraint; eliminates operating a separate Redis instance.

## DEC-003: Supabase Auth without a login proxy
- **Decision:** Clients sign in directly with Supabase Auth; FastAPI verifies tokens against Supabase Auth (`AUTH_MODE=supabase`) and resolves authoritative role from `profiles.role`.
- **Tradeoff:** Free-tier Supabase Auth does not stream failed-login events to FastAPI. Documented honestly in `docs/THREAT_MODEL.md`.

## DEC-004: Lazy-load ML/SHAP & rule-first safety scoring
- **Decision:** Never import `scikit-learn`, `xgboost`, or `shap` at app startup or in the SOS path. Run rule-based scoring as the default and lazy-load ML with pure-Python fallbacks.
- **Reason:** Safety rule (SOS never depends on ML/LLM) and Windows Application Control blocks SHAP's `_cutils` DLL on the development machine. Full ML/SHAP runs in Linux CI.

## DEC-005: Additive relational migration preserving `backend_records`
- **Decision:** Introduce typed relational tables + PostGIS + RLS in additive Supabase CLI migrations without dropping or resetting `backend_records`.
- **Reason:** Zero data loss; live DB audit required before any `npx supabase db push`.

## DEC-006: New Supabase key variable names
- **Decision:** Use `SUPABASE_SECRET_KEY` (backend only) and `VITE_SUPABASE_PUBLISHABLE_KEY` (frontend). Keep all secret values out of Git and logs.
