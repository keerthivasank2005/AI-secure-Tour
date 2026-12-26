# Threat Model — AI-SecureTour

## 1. Assets to Protect
1. **Tourist safety & SOS availability** (highest priority: an SOS must never be silently dropped, blocked, or forged).
2. **Precise tourist location & movement history** (high privacy sensitivity).
3. **Medical notes, phone numbers, and consent records.**
4. **Operator/Admin authority** (ability to read all emergencies and change incident status).
5. **Server credentials** (`SUPABASE_SERVICE_ROLE_KEY`, database pooler password, Gemini API key, FCM credentials).
6. **Model/agent integrity** (preventing prompt injection from triggering unauthorized actions or leaking another user's data).

## 2. Trust Boundaries
- **Tourist device (`mobile/`) ↔ FastAPI / Supabase:** Untrusted network and potentially compromised/rooted device or mock GPS app.
- **Operator browser (`dashboard/`) ↔ FastAPI / Supabase Realtime:** Authenticated higher-privilege client; all accesses must be authorized and audited.
- **FastAPI ↔ Supabase PostgreSQL (session pooler):** Privileged server connection that can bypass RLS; code-level ownership & role checks are mandatory.
- **FastAPI ↔ External APIs (Gemini LLM, Overpass, OSM tiles, FCM):** Untrusted external outputs, subject to outage or rate limits.
- **User text / retrieved data ↔ LangGraph agent:** Treated as untrusted; never directly interpolated into privileged operations.

## 3. STRIDE Analysis & Mitigations

| Threat | Example in AI-SecureTour | Mitigation | Residual Risk / Status |
|---|---|---|---|
| **Spoofing** | Attacker sends `tourist_id: "victim"` in SOS body (seen in current repo) | Verify Supabase JWT on every route; derive `user_id` strictly from token `sub` | Fixed in S0/M1 |
| **Tampering** | Tourist edits `profiles.role` to `ADMIN` or sends `status: TIMEOUT` | RLS blocks role edits; Pydantic schemas forbid `role`; only server worker escalates check-ins | Planned M1/M3 |
| **Tampering (SOS)** | Duplicate/replayed SOS requests flood operator queue | Client `Idempotency-Key` with `UNIQUE` DB constraint; return existing record | Planned S0/M2 |
| **Repudiation** | Operator views tourist location or resolves SOS without trace | Append-only `audit_logs` on every operator read/update | Planned M2 |
| **Info Disclosure** | Tourist A reads Tourist B's SOS/location (IDOR) | RLS on every table (`pgTAP` tested) + explicit FastAPI ownership checks (`pytest` tested) | Planned S0/M1 |
| **Info Disclosure (Logs)** | Precise GPS, JWTs, or emails leaked to logs/Sentry | Structured logging scrubber; Sentry `before_send` scrubbing | Planned M1 |
| **Info Disclosure (Secrets)** | `.env` or hardcoded `JWT_SECRET` committed to Git | Remove hardcoded defaults; keep `.env` out of Git; run `gitleaks` in CI | Staged cleanup; S0/M8 |
| **DoS** | LLM outage or blocked SHAP DLL crashes API / blocks SOS | Zero ML/LLM imports on SOS path; lazy ML load; fixed agent fallback; Call 112 & SMS | S0/M2/M6 |
| **DoS (Abuse)** | Bot floods public or SOS endpoints | Rate limiting on public/agent routes; generous per-user SOS limits that never drop real alerts | Planned M5 |
| **Elevation of Privilege** | Prompt injection asks agent to call `create_emergency` or read another user | Tools bound server-side to verified `user_id`; confirmation interrupt required; ≥60 eval tests | Planned M6 |

## 4. Failed-Login Capture Limitation (Supabase Auth Decision)
Because we use **Supabase Auth** directly (no custom login proxy, which would add a bypassable attack surface and handle raw passwords):
- **What we detect:** API rate-limit violations, `401`/`403`/IDOR attempts, honeytoken hits, unusual session/device fingerprints seen by FastAPI, and unverified GPS anomalies.
- **What we do NOT automatically detect on Supabase Free tier:** Every individual failed password login attempt inside Supabase Auth (free tier does not provide real-time Auth log drains/webhooks to our FastAPI server).
- **Mitigation:** Rely on Supabase Auth's built-in rate limiting, password rules, email confirmation, and optional CAPTCHA. Document this limitation honestly in the final report.

## 5. GPS Integrity Honesty
- Android mock-location flags, impossible travel speed, sudden jumps, and poor accuracy can occur legitimately (tunnels, cell-tower fallback, bad hardware, airplane mode).
- Therefore, flagged telemetry is stored and shown strictly as **`UNVERIFIED`** with reasons — **never** automatically labeled "spoofing" and **never** allowed to block or downgrade an SOS.

## 6. OWASP API & Mobile Top-10 Mapping (Checklist for M8)
- **API1 BOLA / IDOR:** Mitigated by JWT identity + RLS + ownership checks + `pgTAP`/`pytest`.
- **API2 Broken Auth:** Supabase Auth JWT verification; `$plain$` password fallback deleted in S0.
- **API3 Object Property Level Auth:** Strict Pydantic v2 schemas (`extra="forbid"` where appropriate), explicit response models.
- **API4 Unrestricted Resource Consumption:** Rate limits, pagination, Overpass caching, Procrastinate concurrency caps.
- **API5 BFLA:** `OPERATOR`/`ADMIN` role dependencies verified on every admin/SOC route.
- **API8 Security Misconfiguration:** Strict CORS allowlist (no `*` with credentials), security headers, debug endpoints gated.
- **Mobile Storage & Transport:** HTTPS only (dev HTTP explicitly scoped to local testing), secure storage for tokens, minimal local Drift PII retention.
- **Secrets Scanning:** `gitleaks` + `Semgrep` + `pip-audit` run in GitHub Actions CI.
