# AI-SecureTour

AI-SecureTour is an **academic prototype** for an AI- and cybersecurity-assisted tourist safety and emergency response platform.

> **Disclaimer:** AI-SecureTour is **not** a certified emergency service and has **no** connection to real police, fire, or ambulance dispatch. Demo and test alerts must never contact real emergency services.

## Current Status
- **Completed:** `M0` — Requirements, architecture, data model & migration plan, API contract, threat model, and test plan (see [`docs/`](docs/)).
- **Next:** `S0` — Stabilise existing prototype (rename folders, retire legacy `frontend/`, decouple ML/SHAP imports for Windows, remove hardcoded secrets, protect routes, fix SOS fast path).

## Planned Architecture
- **Tourist App (`mobile/` — currently `aisecuretour_mobile/`):** Flutter (Android), Riverpod, `go_router`, Freezed, Dio, Drift offline queue, `geolocator` foreground service, `maplibre_gl`, Firebase Cloud Messaging, Call 112 & SMS fallback.
- **Operator & SOC Dashboard (`dashboard/` — currently `frontend_react/`):** React, TypeScript, Vite, TanStack Query, Tailwind, shadcn/ui, MapLibre GL, Supabase Realtime.
- **Backend (`backend/`):** Python, FastAPI (modular monolith), Pydantic v2, SQLAlchemy async over Supabase session pooler, **Procrastinate** background worker (Postgres-backed, no Redis), `uv`, `Ruff`.
- **Database (`database/`):** Supabase PostgreSQL + PostGIS, Supabase Auth, Realtime, `npx supabase` migrations, `pgTAP` RLS tests in GitHub Actions.
- **AI / ML / Agent:** Rule-based safety scoring (default) + shadow Isolation Forest, XGBoost, SHAP, MLflow; LangGraph safety agent with Postgres checkpointer and Gemini API behind a swappable adapter.
- **Localization:** `en`, `ta`, `hi`, `te`, `ml`, `kn` (fixed, reviewed strings for critical safety messages).

## Repository Layout
| Path | Description |
|---|---|
| `aisecuretour_mobile/` | Flutter Android tourist app (scheduled for `git mv` to `mobile/` in S0) |
| `frontend_react/` | React operator dashboard (scheduled for `git mv` to `dashboard/` in S0) |
| `frontend/` | Legacy vanilla HTML/JS + Capacitor app (scheduled for retirement in S0) |
| `backend/` | FastAPI backend, engines, and tests |
| `database/` | Supabase SQL schema and upcoming CLI migrations |
| `docs/` | M0 design & engineering specifications |
| `AGENTS.md` | Standing workflow, safety, security, and privacy rules |

## Documentation
- [Standing Rules (`AGENTS.md`)](AGENTS.md)
- [Software Requirements & Milestones (`docs/SRS.md`)](docs/SRS.md)
- [System Architecture (`docs/ARCHITECTURE.md`)](docs/ARCHITECTURE.md)
- [Data Model & Migration Plan (`docs/DATA_MODEL.md`)](docs/DATA_MODEL.md)
- [API Specification (`docs/API.md`)](docs/API.md)
- [Threat Model (`docs/THREAT_MODEL.md`)](docs/THREAT_MODEL.md)
- [Test Plan (`docs/TEST_PLAN.md`)](docs/TEST_PLAN.md)

## Safety & Security Principles
- **SOS never depends on ML libraries, the LLM, risk scores, or trust score.** It commits to PostgreSQL first and triggers scoring/notifications asynchronously.
- SOS requests use a client-generated `Idempotency-Key` and offline retry queue. The app shows **"sent"** only after server confirmation; otherwise it shows **"not delivered"** with **Call 112** and prefilled **SMS** fallback.
- **Safety Risk**, **Security Risk**, and **Emergency Trust** scores stay strictly separate. Location anomalies are labeled **"unverified"**, never automatically "spoofing".
- **Row Level Security (RLS)** on every exposed table plus explicit ownership/role checks in FastAPI. Identity always comes from the verified Supabase Auth token.
- No secrets in Git; keep `.env` ignored and use `.env.example` templates.

## Roadmap
| Milestone | Focus |
|---|---|
| `M0` | Requirements & design docs *(done)* |
| `S0` | Stabilise: boot without ML/SHAP DLLs, protect routes, remove hardcoded secrets, fix SOS path, rename folders & retire `frontend/` |
| `M1` | Supabase migrations, typed relational PostGIS schema, Supabase Auth JWT verification, RLS + `pgTAP` CI |
| `M2` | SOS end-to-end (phone → dashboard), Drift offline queue, Call 112/SMS fallback, audit log, FCM push |
| `M3` | Location tracking, PostGIS geofencing, server-side check-in timers & escalation |
| `M4` | Rule-based Safety Engine, synthetic data generator, shadow Isolation Forest/XGBoost/SHAP/MLflow, model card |
| `M5` | Security Risk score, rate limits, honeytoken, GPS `unverified` checks, Emergency Trust score |
| `M6` | LangGraph agent with confirmation interrupts & fallback, 6-language localization, ≥60 eval cases |
| `M7` | Silent Companion, Group Safety, Panic-Proof UI, offline info, cached Overpass services, heatmap, feedback |
| `M8` | OWASP security review, `k6` load test (100+ simulated tourists), accessibility pass, demo & final report |
