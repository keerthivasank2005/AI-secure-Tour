# API Specification — AI-SecureTour

All endpoints live under `/api/v1` and are generated/documented via FastAPI **OpenAPI 3.1** (`/openapi.json`). TypeScript clients in `dashboard/` are generated from this contract.

## 1. Conventions
- **Authentication:** `Authorization: Bearer <supabase_access_token>` required on every endpoint except `/health`, `/api/v1/services/public` (if cached public read), and the decoy honeytoken route.
- **Identity:** Derived **strictly** from the verified Supabase JWT (`sub` → `user_id`, role loaded from `profiles.role`). Request body fields like `user_id` or `tourist_id` are ignored or rejected.
- **Standard Error Shape:**
  ```json
  {
    "error": {
      "code": "STRING_CODE",
      "message": "Human-readable localized/safe message",
      "request_id": "uuid"
    }
  }
  ```
- **Rate Limits:** Applied per IP/user on public, auth-adjacent, and agent endpoints. **SOS rate limiting uses generous abuse protection and never drops a genuine emergency.**
- **Logging:** Do not log `Authorization` headers, precise `latitude`/`longitude`, emails, or phone numbers.

## 2. Core Endpoints (Summary)

### Health & Meta
| Method | Path | Auth | Notes |
|---|---|---|---|
| `GET` | `/health` | Public | Returns DB connectivity & worker queue health (no secrets or ML imports required) |

### Profile, Consent & Devices (M1)
| Method | Path | Auth | Notes |
|---|---|---|---|
| `GET` | `/api/v1/me` | `TOURIST+` | Own profile + current consent scopes |
| `PATCH` | `/api/v1/me` | `TOURIST+` | Update `full_name`, `preferred_language`, optional `medical_summary` (never `role`) |
| `POST` | `/api/v1/me/consents` | `TOURIST+` | Append explicit consent change record |
| `POST` | `/api/v1/me/devices` | `TOURIST+` | Register/refresh FCM push token |
| `DELETE` | `/api/v1/me` | `TOURIST+` | Delete account & personal data (requires re-auth/confirmation) |

### Emergency SOS — Safety-Critical Path (S0 / M2)
| Method | Path | Auth | Notes |
|---|---|---|---|
| `POST` | `/api/v1/emergencies/sos` | `TOURIST+` | **Requires `Idempotency-Key` header (UUID).** Optional `latitude`, `longitude`, `accuracy_m`, `battery_level`, `is_demo`. **Emergency type is optional.** Commits first, enqueues Procrastinate job, returns `201` (`200` if duplicate key). |
| `PATCH` | `/api/v1/emergencies/{id}/type` | Owner | Set or update optional emergency type (`medical`, `personal_safety`, `accident`, `lost`, `other`) after SOS is sent |
| `GET` | `/api/v1/emergencies/mine` | `TOURIST+` | List authenticated user's own SOS records (paginated) |
| `GET` | `/api/v1/emergencies/{id}` | Owner or `OPERATOR/ADMIN` | Ownership enforced; operator read writes `audit_logs` |
| `GET` | `/api/v1/emergencies` | `OPERATOR/ADMIN` | Operator triage queue (filter by `status`, `is_demo`, pagination). Writes `audit_logs` |
| `PATCH` | `/api/v1/emergencies/{id}/status` | `OPERATOR/ADMIN` | Transition `NEW → ACKNOWLEDGED → RESPONDING → RESOLVED`, optional `operator_notes`. Writes `audit_logs` & enqueues FCM push |

### Location, Zones & Check-Ins (M3)
| Method | Path | Auth | Notes |
|---|---|---|---|
| `POST` | `/api/v1/locations` | `TOURIST+` | Consent-gated telemetry ingestion; triggers PostGIS zone check & async safety scoring |
| `GET` | `/api/v1/risk-zones` | Authenticated | List active PostGIS risk zones as GeoJSON |
| `POST` | `/api/v1/checkins` | `TOURIST+` | Start a server-side check-in timer (`due_in_seconds`); schedules Procrastinate escalation job |
| `POST` | `/api/v1/checkins/{id}/respond` | Owner | `CONFIRMED_SAFE` or `NEED_HELP` (clients can **never** submit `TIMEOUT` directly; only the server worker escalates) |

### Safety Risk Engine (M4)
| Method | Path | Auth | Notes |
|---|---|---|---|
| `GET` | `/api/v1/safety/me` | `TOURIST+` | Latest rule-based score (0–100), band (`SAFE`, `WARNING`, `HIGH_RISK`, `CRITICAL`), and plain-language `reasons` |
| `GET` | `/api/v1/safety/users/{user_id}` | `OPERATOR/ADMIN` | Audited read for authorized operator triage |
| `GET` | `/api/v1/safety/heatmap` | Authenticated | Privacy-preserving aggregated grid/zone counts (no individual tracks) |

### Security, GPS Integrity & Emergency Trust (M5)
| Method | Path | Auth | Notes |
|---|---|---|---|
| `GET` | `/api/v1/security/status` | `OPERATOR/ADMIN` | Current Security Risk score (0–100) and event summary |
| `GET` | `/api/v1/security/events` | `OPERATOR/ADMIN` | Paginated security events |
| `GET` | `/api/v1/trust/emergencies/{id}` | `OPERATOR/ADMIN` | Separate Emergency Trust score + `verification_state` (`VERIFIED` / `UNVERIFIED`) + reasons. **Advisory only.** |
| `GET/POST` | `/api/v1/security/internal-debug-keys` | Public (decoy) | Honeytoken endpoint; logs event & returns decoy error |

### Safety Agent (M6)
| Method | Path | Auth | Notes |
|---|---|---|---|
| `POST` | `/api/v1/agent/chat` | `TOURIST+` | Runs LangGraph agent bound to verified `user_id`. May return a confirmation interrupt payload for `create_emergency` / `notify_operator`. Falls back cleanly if LLM is down |
| `POST` | `/api/v1/agent/confirm` | `TOURIST+` | Resumes a pending confirmation interrupt (`approve: true/false`) |

### Unique Features (M7)
- `POST /api/v1/companion/links`, `DELETE /api/v1/companion/links/{id}`, `GET /api/v1/companion/view/{token}` (token-hashed, expiring, revocable)
- `POST /api/v1/groups`, `POST /api/v1/groups/join`, `GET /api/v1/groups/{id}`, `POST /api/v1/groups/{id}/leave`
- `GET /api/v1/services/nearby?lat=...&lng=...` (from cached Overpass table)
- `POST /api/v1/debriefs`, `PATCH /api/v1/admin/debriefs/{id}/approve`

## 3. Supabase Realtime Channels
- `emergencies` table changes streamed to authenticated `OPERATOR`/`ADMIN` clients filtered by RLS.
- Tourists subscribe only to their own `emergencies` and `checkins` rows (filtered by RLS).
- All mutations go through FastAPI so validation, idempotency, state transitions, and audit logs are never bypassed.

## 4. Legacy Endpoints Being Deprecated in S0/M1
- `/auth/register`, `/auth/login` (replaced by Supabase Auth directly)
- Unauthenticated `/emergency/list`, `/safety/risk-score/{id}`, `/security/events`, `/companion/status/{id}`, `/simulation/*` (protected in S0; `/simulation/*` gated behind `ENVIRONMENT=development` + `ADMIN` role)
