# AI-SecureTour — Standing Rules (`AGENTS.md`)

AI-SecureTour is an academic prototype: an AI + cybersecurity tourist safety and intelligent emergency response platform. It is **not** a certified emergency service and has **no** connection to real police, fire, or ambulance dispatch.

## Repository Layout (Target after S0 rename)
- `mobile/` — Flutter Android tourist app (currently `aisecuretour_mobile/` until S0 `git mv`)
- `dashboard/` — React + TypeScript operator & SOC dashboard (currently `frontend_react/` until S0 `git mv`)
- `backend/` — FastAPI modular monolith + Procrastinate background worker + AI/ML/agent modules
- `database/` — Supabase CLI SQL migrations, seed data, and `pgTAP` RLS tests
- `tests/` — Cross-system integration, Playwright E2E, k6 load tests, agent eval suite
- `docs/` — Requirements, architecture, data model, API, threat model, test plan, progress & decisions

Legacy `frontend/` (vanilla HTML/JS + Capacitor) is scheduled for retirement in S0 after confirming unique features are migrated or explicitly dropped.

## Workflow Rules
- Read existing code before changing it and reuse what works.
- Plan first, wait for user approval before writing code.
- Work on **one milestone only**, on its own Git branch, then stop when its checks pass.
- Never claim something works without running it. Report the exact command and result.
- Never delete or weaken a test to make it pass.
- Ask before any paid service, destructive command, data change, database reset, or deployment.
- Check current official docs before adding a library; use stable releases, pin versions, and commit lockfiles.
- Propose a replacement if a chosen tool is unmaintained or fails on Windows.
- After each milestone, update `docs/PROGRESS.md` and `docs/DECISIONS.md`.

## Database & Migrations
- **Supabase PostgreSQL with PostGIS** is the only database.
- Schema changes go **only** through Supabase migration files (`npx supabase migration new ...`).
- Never reset or drop the hosted Supabase database.
- Show SQL and wait for user approval before running `npx supabase db push`.
- Replace the legacy generic JSONB `backend_records` table incrementally; never lose existing data.

## Security & Privacy Rules
- Enable **Row Level Security (RLS)** on every table exposed via Supabase APIs.
- Because the backend database/service-role connection can bypass RLS, **every FastAPI endpoint must also enforce explicit ownership and role checks** in code.
- Prove with automated tests (`pgTAP` and `pytest`) that Tourist A cannot read or modify Tourist B's data.
- Use **Supabase Auth** and verify its JWT/access tokens in FastAPI. **No custom JWT signing or password hashing.**
- Take user identity **only** from the verified auth token, never from the request body, URL parameters, or LLM output.
- Keep `SUPABASE_SERVICE_ROLE_KEY`, database passwords, and LLM API keys strictly on the server. No secrets in Git; keep `.env` out of Git and maintain `.env.example`.
- Validate all inputs with Pydantic v2; rate-limit public endpoints. Rate limits must **never** drop a genuine SOS.
- Record explicit user consent, enforce data retention limits, and audit-log every operator access to tourist data.
- Do **not** log precise coordinates, auth tokens, passwords, phone numbers, or other personal details.

## Safety Rules (Never Break)
- **SOS never depends on the LLM, ML libraries (scikit-learn/XGBoost/SHAP), risk scores, or trust score.**
- No score may ever reject, delay, downgrade out of sight, or hide an SOS.
- SOS requests carry a client-generated `Idempotency-Key` and are retried from an offline queue until the server confirms persistence.
- The SOS fast path commits to PostgreSQL **first**, returns confirmation, and **only afterwards** enqueues scoring, trust evaluation, and notifications via Procrastinate.
- The mobile app shows **"sent"** only after receiving server confirmation. Otherwise it shows **"not delivered"** and offers direct **Call 112** and prefilled **SMS** fallback.
- Keep **Safety Risk**, **Security Risk**, and **Emergency Trust** scores strictly separate (never merge into one opaque score).
- Location anomalies are labeled **"unverified"**, never automatically "spoofing".
- Label all synthetic ML datasets as synthetic; never present synthetic metrics as real-world accuracy.
- Demo and test alerts must **never** contact real emergency services.

## Code & Localization Standards
- Typed Python (FastAPI, Pydantic v2, SQLAlchemy async, Ruff), typed TypeScript (strict), strict Dart analysis.
- API contract is OpenAPI; generate TypeScript (and Dart where practical) clients from it.
- All user-facing strings go through localization files for `en`, `ta`, `hi`, `te`, `ml`, `kn`.
- Critical safety and SOS messages use fixed, reviewed strings — never live LLM translation.
