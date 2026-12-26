# System Architecture — AI-SecureTour

## 1. Architectural Style
AI-SecureTour is a **modular monolith plus one background worker**, deployed with free-tier friendly managed services:
- **FastAPI API server** (`backend/`): handles verified requests, owns the SOS fast path, enforces ownership/role checks, writes audit logs, serves OpenAPI spec.
- **Procrastinate background worker** (`backend/`): shares the same PostgreSQL database (**no Redis**). Runs post-SOS enrichment, FCM pushes, server-side check-in timers, escalation, zone checks, ML shadow scoring, and retention cleanup.
- **Supabase**: managed PostgreSQL + PostGIS, Supabase Auth, and Realtime (protected by RLS).
- **Clients**:
  - `mobile/` (Flutter Android): tourist app with Drift offline queue, `geolocator` foreground service, `maplibre_gl`, FCM, Call 112 / SMS fallback.
  - `dashboard/` (React + TypeScript + Vite): operator triage queue & SOC view using TanStack Query, MapLibre GL, OpenAPI client, and Supabase Realtime.

## 2. System Context Diagram

```mermaid
flowchart LR
    T["Tourist (Android App / mobile/)"]
    O["Operator / Admin (React Dashboard / dashboard/)"]
    Auth["Supabase Auth"]
    DB["Supabase PostgreSQL + PostGIS + Realtime"]
    API["FastAPI Modular Monolith (backend/)"]
    W["Procrastinate Worker (Postgres-backed)"]
    FCM["Firebase Cloud Messaging"]
    OSM["Hosted OSM Tile Provider + Overpass Cache"]
    LLM["Gemini API (Swappable Adapter)"]

    T -->|Sign in / JWT| Auth
    O -->|Sign in / JWT| Auth
    T -->|HTTPS + Bearer JWT| API
    O -->|HTTPS + Bearer JWT| API
    O <-->|Realtime (RLS-filtered)| DB
    API -->|SQLAlchemy Async / Session Pooler| DB
    API -->|Enqueue jobs| DB
    W <-->|Poll & execute jobs| DB
    W -->|Push alerts| FCM
    FCM -->|Background alerts| T
    FCM -->|Alerts| O
    T -->|Tiles| OSM
    O -->|Tiles| OSM
    API -->|Optional, non-SOS only| LLM
```

## 3. SOS Fast Path & Async Enrichment (Safety-Critical)

> **Rule:** SOS never depends on the LLM, ML libraries, risk scores, or trust score.

```mermaid
sequenceDiagram
    participant App as Flutter App (Drift Queue)
    participant API as FastAPI /emergencies/sos
    participant DB as Postgres + PostGIS
    participant W as Procrastinate Worker
    participant RT as Supabase Realtime
    participant Dash as Operator Dashboard
    participant FCM as Firebase Cloud Messaging

    App->>App: Persist SOS + Idempotency-Key in Drift
    App->>API: POST /api/v1/emergencies/sos (Bearer JWT + Idempotency-Key)
    alt Offline or Server Error
        App->>App: Show "Not delivered" + Call 112 & SMS fallback
        App->>App: Retry with exponential backoff
    else Server Reachable
        API->>API: Verify Supabase JWT (identity from token)
        API->>DB: INSERT emergency (ON CONFLICT idempotency_key DO NOTHING) + COMMIT
        DB-->>RT: Broadcast INSERT to operators (RLS)
        RT-->>Dash: Live SOS appears immediately
        API->>DB: Enqueue post_sos_enrich & notify_sos jobs (best effort)
        API-->>App: 201 Created / 200 OK (confirmed id + status)
        App->>App: Mark Drift item confirmed, show "Sent", offer optional type picker
    end
    W->>DB: Dequeue post_sos_enrich
    W->>DB: Compute GPS unverified check, Safety snapshot, Trust score (operator context only)
    W->>FCM: Send push notifications to operator & tourist status updates
```

## 4. Modular Monolith Backend Layout
Inside `backend/app/`:
- `core/` — config (no hardcoded secret defaults), Supabase JWT verification, logging scrubber, rate limiting, Procrastinate app.
- `db/` — SQLAlchemy async engine (Supabase session pooler), typed ORM models, session dependency.
- `modules/auth_profile/` — profile, consent records, devices, account deletion.
- `modules/emergency/` — SOS fast path (idempotent), status state machine, operator assignment, audit hooks.
- `modules/location/` — consent-gated telemetry, PostGIS zone checks, server-side check-ins.
- `modules/safety/` — rule-based scorer (default), feature extraction, lazy-loaded ML shadow scoring (Isolation Forest, XGBoost, SHAP, MLflow).
- `modules/security/` — security events, Security Risk score, honeytoken, session anomaly hooks.
- `modules/trust/` — GPS `unverified` integrity checks, operator-advisory Emergency Trust score.
- `modules/agent/` — LangGraph workflow, Postgres checkpointer, Gemini adapter, bound tools, confirmation interrupts, fixed fallback.
- `modules/companion/`, `modules/group/`, `modules/services/`, `modules/feedback/` — M7 modules.
- `worker/` — Procrastinate tasks (post-SOS enrichment, check-in timer escalation, FCM dispatch, Overpass cache refresh, retention cleanup).

### Windows / ML DLL Decoupling
Because SHAP's native `_cutils` DLL is blocked by Windows Application Control on the development machine:
- `modules/emergency/` and app startup **never** import `scikit-learn`, `xgboost`, `shap`, or `mlflow`.
- ML modules are imported lazily inside the safety shadow scorer / worker and wrapped with clean fallback reporting so the API and tests always boot cleanly on Windows. Full ML + SHAP training/evaluation runs in Linux CI (GitHub Actions) or environments without DLL blocks.

## 5. Auth, Authorization & RLS Boundary

```mermaid
flowchart TD
    Req["Incoming HTTP Request"]
    JWT["Verify Supabase JWT"]
    Id["Extract user_id + role from token"]
    Role["Check RBAC role & explicit ownership"]
    Audit["Write audit_logs (if OPERATOR/ADMIN reads tourist data)"]
    DB["SQLAlchemy Async Query"]
    RLS["Postgres RLS (enforced for client/Realtime access)"]

    Req --> JWT -->|Valid| Id --> Role --> Audit --> DB
    JWT -->|Missing / Invalid| R401["401 Unauthorized"]
    Role -->|Forbidden| R403["403 Forbidden + record security_event"]
    ClientRT["Dashboard Realtime / Client Read"] --> RLS
```

- **Why both FastAPI checks AND RLS?** FastAPI connects via the Supabase session pooler as a privileged DB role that can bypass RLS. Therefore:
  1. Every client-facing table has strict RLS policies tested with `pgTAP` in GitHub Actions.
  2. Every FastAPI handler explicitly filters by verified `user_id` or checks `OPERATOR`/`ADMIN` role.

## 6. Agent Architecture (M6)
```mermaid
flowchart LR
    U["User message"] --> Guard["Input length/sanitization + verified user_id binding"]
    Guard --> LG["LangGraph StateGraph (Postgres Checkpointer)"]
    LG --> LLM["LLMProvider Adapter (Gemini API)"]
    LLM -->|Tool calls| Tools["Bound Tools (user_id from token)"]
    Tools -->|Read tools| Read["location / safety / security / services / checkin"]
    Tools -->|Sensitive tools| Int["Human Confirmation Interrupt"]
    Int -->|User confirms| Exec["create_emergency / notify_operator"]
    LLM -->|Timeout / 429 / Error| FB["Fixed Reviewed Fallback + SOS & Call 112"]
```

## 7. Key Architecture Decisions
- **Procrastinate over Redis/Dramatiq:** Avoids running or paying for a separate Redis instance on free tiers and reuses our single PostgreSQL database.
- **SQLAlchemy async over Supabase session pooler:** Gives typed relational queries, explicit transactions, and clean async support. (`statement_cache_size=0` should be configured only if using transaction pooler; session pooler supports prepared statements.)
- **Hosted OSM tiles + cached Overpass:** Free-tier friendly; Overpass is cached in Postgres so live requests don't hit public Overpass rate limits.
- **Legacy `frontend/` retired in S0:** Replaced by `mobile/` (Flutter) and `dashboard/` (React/TS).
