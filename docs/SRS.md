# Software Requirements Specification (SRS) — AI-SecureTour

## 1. Purpose & Scope
AI-SecureTour is an **academic prototype** demonstrating an AI- and cybersecurity-enhanced tourist safety platform with:
- an Android tourist companion app (`mobile/`, Flutter),
- a modular-monolith FastAPI backend + Procrastinate background worker (`backend/`),
- a React + TypeScript operator & SOC dashboard (`dashboard/`),
- Supabase PostgreSQL + PostGIS + Auth + Realtime (`database/`),
- transparent rule-based safety scoring with shadow ML & SHAP explanations,
- cybersecurity event scoring, unverified GPS anomaly checks, and an operator-advisory Emergency Trust score,
- a LangGraph safety assistant using Gemini behind a swappable adapter,
- six-language localization (`en`, `ta`, `hi`, `te`, `ml`, `kn`).

> **Disclaimer:** This system is **not** a certified emergency service and does **not** connect to real police, fire, or ambulance dispatch. Test and demo alerts must never contact real emergency services.

### Project Constraints
- **Team & Schedule:** 1 developer, 18–24 weeks.
- **Budget:** Free tiers only (hosted Supabase dev project, no local Docker, free-tier OSM tiles, Gemini free tier, GitHub Actions free tier).
- **Test Device:** 1 physical Android phone.
- **Database Tooling:** `npx supabase` for migrations; GitHub Actions for `pgTAP` tests.
- **Jobs:** **Procrastinate** backed by PostgreSQL (no Redis).
- **Auth:** Supabase Auth (no custom JWTs, no password handling in FastAPI, no login proxy).

## 2. User Roles
| Role (`profiles.role`) | Capabilities |
|---|---|
| `TOURIST` | Manages own profile/consent/devices, sends location & check-ins, triggers/views own SOS, uses assistant, manages optional companion links & groups, submits post-incident feedback |
| `OPERATOR` | Views active/historical SOS queue & consented incident details, updates SOS status (`NEW → ACKNOWLEDGED → RESPONDING → RESOLVED`), adds notes, views unverified anomalies and trust scores (all reads audited) |
| `ADMIN` | Manages risk zones, views SOC security events, reviews/approves anonymized feedback, manages retention and roles (all actions audited) |

## 3. Functional Requirements

### 3.1 Authentication & Onboarding (M1)
- **FR-AUTH-1:** Users register and sign in through Supabase Auth in both mobile and dashboard apps.
- **FR-AUTH-2:** FastAPI verifies Supabase access tokens (JWT/JWKS) on every protected route and extracts `user_id` and role from the verified identity (never from body/URL).
- **FR-AUTH-3:** Onboarding captures explicit, revocable consent toggles for exact location sharing, medical summary (optional), last-known route, and device telemetry — so SOS never pauses for consent prompts.
- **FR-AUTH-4:** Users can delete their account and associated personal data (subject to required anonymized audit records).

### 3.2 Emergency SOS (S0 / M2)
- **FR-SOS-1:** Press-and-hold SOS button with brief cancel protection triggers immediately with no pre-SOS questionnaire. Emergency type can be selected *after* the SOS is sent.
- **FR-SOS-2:** Every SOS includes a client-generated UUID `Idempotency-Key`. Retries with the same key return the existing emergency record without creating duplicates.
- **FR-SOS-3:** FastAPI commits the SOS row to PostgreSQL **first**, returns `201 Created` (or `200 OK` on duplicate key), and **then** enqueues background jobs (risk snapshot, GPS check, trust score, FCM push, operator notification).
- **FR-SOS-4:** If offline or unconfirmed, the app persists the SOS in a local Drift queue, retries automatically with backoff, displays **"not delivered"**, and offers direct **Call 112** and **prefilled SMS** buttons.
- **FR-SOS-5:** The app shows **"sent"** **only** after server confirmation.
- **FR-SOS-6:** Operators transition SOS records through `NEW → ACKNOWLEDGED → RESPONDING → RESOLVED` (and `CANCELLED_BY_USER` / `DEMO` marker where appropriate).
- **FR-SOS-7:** Push notifications (Firebase Cloud Messaging) notify the tourist on status changes and operators on new alerts even when apps are backgrounded.
- **FR-SOS-8:** Every operator read or status change on an SOS writes an immutable entry to `audit_logs`.

### 3.3 Location, Geofencing & Server-Side Check-Ins (M3)
- **FR-LOC-1:** Consent-gated foreground and background Android location tracking (`geolocator` + foreground service) with visible persistent notification.
- **FR-LOC-2:** Risk zones stored as PostGIS `Polygon` geometries (`SAFE_HAVEN`, `WARNING`, `HIGH_RISK`, `CRITICAL_DANGER`).
- **FR-LOC-3:** Server detects zone entry/exit events using PostGIS `ST_Contains` / `ST_DWithin` and sends alerts.
- **FR-CHK-1:** Check-in timers run **on the server** via Procrastinate scheduled jobs so escalation still fires if the phone dies or loses signal.
- **FR-CHK-2:** Unanswered check-in escalates risk and notifies the tourist/operator (never silently drops).
- **FR-LOC-4:** Raw location history is automatically pruned after a configurable retention period (default: 30 days; last-known location kept while account is active or until revoked).

### 3.4 Safety Risk Engine (M4)
- **FR-SAFE-1:** Transparent weighted **rule-based baseline** (0–100) is the default scorer. Bands: `0–30 SAFE`, `31–60 WARNING`, `61–80 HIGH RISK`, `81–100 CRITICAL`.
- **FR-SAFE-2:** Every stored risk score includes structured, plain-language **reasons** (feature contributions).
- **FR-SAFE-3:** Features include route deviation, inactivity duration, zone base risk, and time-of-day.
- **FR-SAFE-4:** Isolation Forest + XGBoost run in **shadow mode** alongside the rule baseline.
- **FR-SAFE-5:** Synthetic data generator is committed in the repo and explicitly labeled `synthetic`. SHAP explanations and MLflow experiment logs are recorded with a Model Card stating limitations.

### 3.5 Cybersecurity, GPS Integrity & Emergency Trust (M5)
- **FR-SEC-1:** Separate **Security Risk Score (0–100)** derived from API abuse/rate-limit hits, authorization violations (403/IDOR attempts), unusual session signals, and honeytoken endpoint triggers.
- **FR-SEC-2:** Because Supabase Auth handles logins directly (no bypassable proxy), failed-login capture limits are documented honestly in `THREAT_MODEL.md`.
- **FR-GPS-1:** GPS integrity checks flag impossible travel speed, sudden jumps, poor accuracy, and mock-provider flags as **`unverified`** (never automatically "spoofing").
- **FR-TRST-1:** Separate **Emergency Trust Score (0–100)** fuses GPS integrity, device signals, session reliability, and consistency for **operator context only**. It never blocks, delays, or hides an SOS.
- **FR-SEC-3:** Include a safe local attack-simulation script targeting only our dev/test API (never third-party systems or real emergency services).

### 3.6 LangGraph Safety Agent & Localization (M6)
- **FR-AGT-1:** LangGraph agent with PostgreSQL checkpointer and Gemini API behind a swappable `LLMProvider` adapter.
- **FR-AGT-2:** Tools (all bound server-side to the verified `user_id`): `get_current_location`, `get_safety_risk`, `get_security_status`, `get_nearby_services`, `create_checkin`, `create_emergency`, `notify_operator`.
- **FR-AGT-3:** `create_emergency` and `notify_operator` require an explicit **user confirmation interrupt** before executing.
- **FR-AGT-4:** Factual safety/service replies come strictly from tool outputs; the agent states when data is unknown.
- **FR-AGT-5:** User text and retrieved data are treated as untrusted input (prompt-injection tested).
- **FR-AGT-6:** If the LLM fails or hits free-tier rate limits, return fixed reviewed guidance plus SOS and Call 112 buttons.
- **FR-L10N-1:** Support `en`, `ta`, `hi`, `te`, `ml`, `kn` via localization files. Critical safety strings are fixed and reviewed (flagged for native-speaker review before final demo), never live-translated by an LLM.

### 3.7 Unique Features (M7 — one branch each)
- **FR-CMP-1:** Silent Companion with expiring, revocable share tokens.
- **FR-GRP-1:** Group Safety with opt-in separation alerts (stronger join codes than the legacy 4-digit code).
- **FR-UI-1:** Panic-Proof UI mode (high contrast, huge tactile controls, Call 112, SMS).
- **FR-OFF-1:** Offline safety info & cached emergency numbers.
- **FR-SVC-1:** Nearby hospitals/police cached from OpenStreetMap Overpass API.
- **FR-HEAT-1:** Privacy-preserving aggregated safety heatmap (no individual tracks).
- **FR-FBK-1:** Post-incident feedback form with explicit opt-in for future evaluation.

## 4. Non-Functional Requirements
- **Availability/Resilience:** SOS fast path has zero runtime dependency on ML DLLs, LLM APIs, or map tile providers.
- **Windows Developer Support:** Core backend & tests must boot on Windows even where native ML DLLs (e.g. SHAP `_cutils`) are blocked by Application Control.
- **Performance:** Target ≥100 simulated concurrent tourists with simultaneous SOS bursts measured with `k6` in M8 (report only measured numbers).
- **Privacy:** No precise coordinates, tokens, phone numbers, or emails in application logs.
- **Observability:** Structured logging + Sentry error reporting (with PII scrubbing).
- **Accessibility:** Readable contrast, large SOS tap targets (≥48dp / full-width Panic UI), screen-reader labels.

## 5. Legacy `frontend/` Audit (to retire in S0)
Unique items observed in legacy `frontend/` before retirement:
- Web Audio API beep + 3-second abort countdown modal (`frontend/js/companion.js`) → superseded by Flutter press-and-hold SOS + cancel protection in M2.
- Circular SVG risk gauge + horizontal SHAP bars (`frontend/js/chart.js`) → migrate concept to Flutter/React components in M4.
- 4-mode vanilla switcher + Capacitor Android wrapper (`frontend/capacitor.config.json`) → superseded by native Flutter Android (`mobile/`) and React dashboard (`dashboard/`).

## 6. Milestone Plan, Tasks, Acceptance Criteria & Cuts

| Milestone | Small Tasks | Testable Acceptance Criteria | Can Cut If Short on Time? |
|---|---|---|---|
| **M0** Requirements & Design | Write `AGENTS.md`, `SRS.md`, `ARCHITECTURE.md`, `DATA_MODEL.md`, `API.md`, `THREAT_MODEL.md`, `TEST_PLAN.md`; note live-DB inspection blocker | All 7 docs exist, internally consistent, approved by user; no app code modified | Keep |
| **S0** Stabilise | `git mv` `aisecuretour_mobile/` → `mobile/`, `frontend_react/` → `dashboard/`; retire `frontend/`; lazy-load ML/SHAP so backend boots on Windows; remove hardcoded secrets & `$plain$` fallback; protect routes; fix `next_backend_sequence` arg & CORS; add `Idempotency-Key` stub & stop SOS blocking on scores; untrack `.pyc` | FastAPI boots with SHAP blocked; `pytest` runs & passes; unauthenticated requests to protected routes return `401`; no hardcoded secret defaults | Keep (unblocks everything) |
| **M1** Supabase Schema, Auth, RLS | Add `npx supabase` migrations (typed relational tables + PostGIS + RLS); compare/migrate live DB safely; swap FastAPI to verify Supabase JWTs; wire Supabase Auth in `mobile/` & `dashboard/`; add GitHub Actions CI + `pgTAP` cross-user tests; switch to `uv` & `Ruff` | Clean clone checks pass in CI; `pgTAP` proves Tourist A cannot read/update Tourist B's rows; app & dashboard log in via Supabase Auth | Keep |
| **M2** SOS End to End | Press-and-hold SOS + cancel; idempotent `POST /api/v1/emergencies/sos`; Drift offline queue; Call 112 + prefilled SMS; optional post-SOS emergency type; operator queue (`NEW→ACKNOWLEDGED→RESPONDING→RESOLVED`); `audit_logs`; FCM push; Procrastinate worker scaffold | Real Android phone sends SOS → appears live on dashboard; duplicate `Idempotency-Key` creates 1 row; airplane-mode test queues & delivers on reconnect; shows "not delivered" + 112/SMS when offline | Keep (core demo) |
| **M3** Location & Check-ins | Consent-gated foreground/background Android tracking; PostGIS risk zones & entry/exit detection; Procrastinate server-side check-in timers & escalation; location retention job | Recorded GPS route triggers zone entry/exit; check-in escalates with phone offline/killed; battery drain measured on real phone | Keep simplified (foreground + manual check-in if needed) |
| **M4** Safety Engine | Rule baseline + stored reasons; features (route deviation, inactivity, zone, time); synthetic data generator (labeled); Isolation Forest + shadow XGBoost + SHAP + MLflow (graceful fallback if SHAP DLL blocked locally, run full ML in CI/Linux); model card | Rule scorer outputs 0–100 + bands + reasons; synthetic generator reproducible; model card compares XGBoost vs rules with honest caveats | Cut MLflow/shadow XGBoost first; keep rule baseline + reasons |
| **M5** Security & Integrity | `security_events` & Security Score; rate limiting; session anomaly checks; honeytoken; GPS `unverified` anomaly checks; Emergency Trust Score; local safe attack-sim script | Low trust score proved by test **not** to delay/reject SOS; attack-sim triggers security score & honeytoken alert locally | Keep SOS-independence proof; simplify session anomalies |
| **M6** Agent & 6 Languages | LangGraph + Postgres checkpointer + Gemini adapter; 7 bound tools; confirmation interrupts for `create_emergency`/`notify_operator`; LLM-down fallback; `en/ta/hi/te/ml/kn` l10n; ≥60 eval cases (all languages, wrong-user, prompt injection, urgent) | Confirmation interrupt blocks unconfirmed emergency tool calls; LLM-down returns fixed guidance + 112; eval report shows pass/fail rates honestly | Cut LLM polish before static 6-lang safety strings |
| **M7** Unique Features (1 branch each) | Silent Companion (expiring/revocable token); Group Safety; Panic-Proof UI; offline safety info; Overpass cached services; aggregated heatmap; post-incident feedback | Each feature branch passes its own tests & review before merge | **Cut Group Safety & heatmap first** |
| **M8** Hardening & Demo | OWASP API/Mobile checklist; `k6` 100+ simulated tourists + concurrent SOS; accessibility pass; seeded demo script; deployment guide; final report material & diagrams | Only measured results reported; limitations listed; Semgrep/gitleaks/pip-audit run & triaged | Keep demo + security review |
