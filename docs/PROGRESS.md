# Progress Log — AI-SecureTour

| Milestone | Branch | Status | Notes |
|---|---|---|---|
| **M0** Requirements & Design | `m0-architecture` | Done (`9d84675`) | Created `AGENTS.md`, `README.md`, and `docs/{SRS,ARCHITECTURE,DATA_MODEL,API,THREAT_MODEL,TEST_PLAN}.md`. Removed `.env` files from Git tracking. |
| **S0** Stabilise | `s0-stabilise` | Done (`300bd23`) | Lazy-loaded ML/SHAP (Windows DLL fix), protected routes with token-derived identity, removed hardcoded secrets/`$plain$`/wildcard CORS, SOS commits first + `Idempotency-Key`, fixed `p_sequence_name` & uppercase roles, untracked `.pyc`, retired legacy `frontend/`. `pytest`: 23 passed. |
| **M1** Supabase Schema, Auth, RLS | `m1-foundation` | In progress | Additive SQL migration written (not pushed — awaiting live DB audit & approval), `pgTAP` RLS isolation tests added, Supabase Auth token verification (`AUTH_MODE=supabase` default), PII-scrubbing log filter, GitHub Actions CI workflow. |
| **M2** SOS End to End | — | Pending | Press-and-hold SOS, Drift offline queue, Call 112/SMS, audit log, FCM push. |
| **M3** Location & Check-ins | — | Pending | Foreground/background tracking, PostGIS zones, Procrastinate server-side timers. |
| **M4** Safety Engine | — | Pending | Rule baseline + reasons, synthetic generator, shadow XGBoost/SHAP/MLflow, model card. |
| **M5** Security & Integrity | — | Pending | Security score, rate limits, honeytoken, unverified GPS checks, Emergency Trust score. |
| **M6** Agent & 6 Languages | — | Pending | LangGraph + Gemini adapter, confirmation interrupts, fallback, 6 langs, ≥60 evals. |
| **M7** Unique Features | — | Pending | One branch per feature. |
| **M8** Hardening & Demo | — | Pending | OWASP review, k6 load test, accessibility, demo & report. |
