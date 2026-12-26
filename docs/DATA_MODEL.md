# Data Model & Migration Plan — AI-SecureTour

## 1. Current State vs. Target State
- **Repo schema ([database/schema.sql](file:///c:/Users/kkeer/Desktop/AI-SecureTour/database/schema.sql)):** Defines `profiles`, `risk_zones`, `emergencies` (with PostGIS & RLS), plus generic JSONB `backend_records` and `backend_sequences`.
- **Known discrepancy in repo:** `database/schema.sql` defines `next_backend_sequence(p_sequence_name TEXT)`, while `backend/app/db/session.py` calls it with `{"sequence_name": sequence_name}`. Also, `emergencies` RLS policies use inline `EXISTS (...)` instead of `public.get_user_role()`, and role casing conflicts (`TOURIST` in SQL vs `tourist` in Python).
- **Live Supabase DB inspection status:** Not accessible from this sandboxed environment. **Action required before M1 migration push:** compare the live hosted schema and row counts against `database/schema.sql` (read-only) so we preserve any existing data before writing backfill migrations.

## 2. Target Entity-Relationship Overview

```mermaid
erDiagram
    profiles ||--o{ consent_records : grants
    profiles ||--o{ devices : registers
    profiles ||--o{ location_history : sends
    profiles ||--o{ emergencies : triggers
    profiles ||--o{ checkins : has
    profiles ||--o{ risk_scores : receives
    profiles ||--o{ security_events : generates
    profiles ||--o{ companion_links : creates
    profiles ||--o{ debriefs : submits
    emergencies ||--o{ audit_logs : audited_by
    emergencies ||--o{ debriefs : reviewed_in
    emergencies ||--o{ trust_assessments : scored_by
    risk_zones ||--o{ zone_events : triggers
    profiles ||--o{ zone_events : experiences
    groups ||--o{ group_members : contains
    profiles ||--o{ group_members : joins
```

## 3. Target Relational Tables (PostgreSQL + PostGIS)

All tables use `UUID` primary keys (`gen_random_uuid()`), `TIMESTAMPTZ` in UTC, explicit `CHECK` constraints, and **uppercase role values** (`TOURIST`, `OPERATOR`, `ADMIN`).

| Table | Purpose & Key Columns | RLS Policy Summary |
|---|---|---|
| `profiles` | Extends `auth.users(id)`: `role`, `full_name`, `phone_e164` (nullable), `preferred_language` (`en/ta/hi/te/ml/kn`), `medical_summary` (optional), `deleted_at`, `created_at`, `updated_at` | User reads/updates own non-role fields; `OPERATOR`/`ADMIN` read all (audited via API). Role changes restricted to `ADMIN` / service role. |
| `consent_records` | Append-only consent ledger: `user_id`, `purpose` (`exact_location`, `medical_info`, `route_history`, `device_telemetry`), `granted`, `policy_version`, `recorded_at` | User reads/inserts own; `OPERATOR` reads consented flags for active SOS. |
| `devices` | Registered devices & push tokens: `user_id`, `fcm_token`, `platform`, `app_version`, `device_fingerprint_hash`, `is_active`, `last_seen_at` | User manages own only; server reads for FCM push. |
| `risk_zones` | PostGIS `Polygon` (SRID 4326): `name`, `zone_type` (`SAFE_HAVEN`, `WARNING`, `HIGH_RISK`, `CRITICAL_DANGER`), `base_risk` (0–100), `night_risk_multiplier`, `description`, `geom`, `is_active` | Public/authenticated read; `ADMIN` write. GiST index on `geom`. |
| `location_history` | Consent-gated telemetry: `user_id`, `location` (`Point, 4326`), `accuracy_m`, `speed_mps`, `is_mock_reported`, `recorded_at`, `expires_at` | User reads own only; **not** exposed broadly to operators unless SOS is active + consented. Retained 30 days. |
| `zone_events` | PostGIS entry/exit log: `user_id`, `zone_id`, `event_type` (`ENTER`, `EXIT`), `occurred_at` | User reads own; `OPERATOR`/`ADMIN` read when authorized. |
| `checkins` | Server-side check-in timers: `user_id`, `trigger_reason`, `status` (`PENDING`, `CONFIRMED_SAFE`, `NEED_HELP`, `ESCALATED`, `CANCELLED`), `due_at`, `procrastinate_job_id`, `responded_at` | User reads/responds own; `OPERATOR` reads escalated. |
| `emergencies` | **SOS core table:** `id`, `user_id`, `idempotency_key` (`UNIQUE`), `status` (`NEW`, `ACKNOWLEDGED`, `RESPONDING`, `RESOLVED`, `CANCELLED_BY_USER`), `emergency_type` (nullable initially, chosen post-SOS), `location` (`Point, 4326`, nullable if GPS unavailable), `location_source`, `battery_level`, `is_demo` (`BOOLEAN DEFAULT false`), `consented_scopes` (`JSONB`), `assigned_operator_id`, `operator_notes`, `created_at`, `updated_at`, `resolved_at` | User inserts/reads own (and cancels own while `NEW`); `OPERATOR`/`ADMIN` read/update status. Published to Supabase Realtime. |
| `risk_scores` | Separate **Safety Risk** history: `user_id`, `rule_score` (0–100), `band` (`SAFE`, `WARNING`, `HIGH_RISK`, `CRITICAL`), `reasons` (`JSONB`), `shadow_ml_score` (nullable), `shadow_model_version` (nullable), `is_synthetic_eval`, `created_at` | User reads own; `OPERATOR`/`ADMIN` read when authorized. |
| `security_events` | Separate **Security Risk** inputs: `user_id` (nullable), `ip_hash` (salted hash, no raw PII log), `event_type` (`RATE_LIMIT`, `AUTHZ_DENIED`, `HONEYTOKEN_HIT`, `SESSION_ANOMALY`), `severity`, `details` (`JSONB`), `created_at` | `ADMIN`/`OPERATOR` (SOC) read only; **no** tourist access. |
| `trust_assessments` | Separate **Emergency Trust** + GPS integrity: `emergency_id` (nullable), `user_id`, `gps_integrity_score` (0–100), `device_signal_score` (0–100), `session_reliability_score` (0–100), `trust_score` (0–100), `verification_state` (`VERIFIED`, `UNVERIFIED`), `reasons` (`JSONB`), `created_at` | `OPERATOR`/`ADMIN` read only (never returned to block SOS; never labels anomalies as confirmed "spoofing"). |
| `audit_logs` | Immutable audit ledger: `actor_id`, `actor_role`, `action`, `target_table`, `target_id`, `reason`, `occurred_at` | Append-only via server; `ADMIN` read. No update/delete policies for clients. |
| `companion_links` | M7 expiring/revocable share links: `user_id`, `token_hash` (SHA-256), `expires_at`, `revoked_at`, `scopes`, `created_at` | User manages own; public read only via FastAPI verifying raw token hash. |
| `groups` / `group_members` | M7 opt-in travel groups: `join_code_hash`, `max_radius_meters`, `leader_id`, `is_active`, member consent flag | Members read own group only; non-members blocked. |
| `cached_services` | Cached OSM Overpass POIs: `osm_id`, `service_type` (`HOSPITAL`, `POLICE`, `FIRE`), `name`, `phone`, `location` (`Point, 4326`), `fetched_at` | Public/authenticated read; worker writes. |
| `debriefs` | M7 post-incident feedback: `emergency_id`, `user_id`, `rating` (1–5), `ai_accuracy_label`, `feedback_text`, `approved_for_training` (`false` by default) | User inserts/reads own; `ADMIN` reviews/approves. |
| `procrastinate_*` | Internal job queue tables managed by Procrastinate | Server DB role only; revoked from `anon`/`authenticated`. |
| `checkpoints` / `checkpoint_*` | M6 LangGraph Postgres checkpointer tables | Server DB role only; revoked from `anon`/`authenticated`. |

## 4. Retention Policy
| Data Type | Default Retention | Deletion Mechanism |
|---|---|---|
| Raw `location_history` | 30 days | Daily Procrastinate job deletes rows where `expires_at < now()` |
| `security_events` / `honeytoken` | 90 days | Daily Procrastinate job |
| Resolved `emergencies` & `audit_logs` | Academic prototype demo period / anonymized on user deletion | Account deletion endpoint nulls PII links while keeping anonymized aggregate counts if needed |
| `companion_links` | Max 24 hours (or revoked immediately) | Token check rejects expired/revoked; weekly cleanup |

## 5. Step-by-Step Migration Path (Zero Data Loss)
Never drop or reset the hosted Supabase database. Every step runs via `npx supabase migration new <name>` and requires user review of SQL before `npx supabase db push`.

1. **Step 0 — Read-only Live Audit (Prerequisite for M1):** Run read-only SQL queries against the hosted project to list existing tables, row counts in `backend_records` (grouped by `collection`), `profiles`, `risk_zones`, `emergencies`, and active policies. Report findings to the user.
2. **Step 1 — Additive Schema Migration:** Create the new typed relational tables, PostGIS GiST indexes, `get_user_role()` helper (with `SET search_path = public`), RLS policies, and `procrastinate` tables alongside existing tables. Do **not** touch `backend_records` yet.
3. **Step 2 — Dry-Run & Backfill:** Write an idempotent backfill script/SQL that reads `backend_records` by `collection`, maps valid rows into typed tables (`risk_zones`, `emergencies`, `consent_records`, `security_events`, `debriefs`), and logs any unmappable rows (never silently dropping them). Verify row counts before and after.
4. **Step 3 — Dual-Read / Cutover:** Switch FastAPI modules to SQLAlchemy async over the Supabase session pooler reading/writing the new typed tables. Keep `backend_records` read-only as a fallback snapshot.
5. **Step 4 — Verification & Deprecation:** Run `pgTAP` RLS tests and `pytest` integration tests against the new tables. Only after explicit user approval in a later milestone, revoke/archive `backend_records` (export backup JSON first).
