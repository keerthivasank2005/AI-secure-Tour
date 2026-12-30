# Security Review — AI-SecureTour (M8)

This review maps the current repository state against **OWASP API Security Top 10** and **OWASP Mobile** guidance. It lists both implemented controls (with test proof) and remaining open gaps honestly.

## 1. OWASP API Top 10 Status

| Risk | Implemented Control | Test Proof | Remaining Gap |
|---|---|---|---|
| **API1 BOLA / IDOR** | Verified token `sub` used as identity; `ensure_owner_or_role()` in FastAPI; RLS enabled in M1 SQL migration | `test_s0_2_*`, `test_m2_*`, `test_m3_*`, `test_m7_*` | Run `pgTAP` (`database/tests/rls_isolation_test.sql`) in CI after initializing `supabase/config.toml` |
| **API2 Broken Authentication** | Removed `$plain$` password fallback & hardcoded `JWT_SECRET`; `AUTH_MODE=supabase` verifies tokens via Supabase Auth | `test_s0_3_*`, `test_m1_supabase_token_*` | Wire Supabase Auth Bearer token into `aisecuretour_mobile/` & `frontend_react/` |
| **API3 Object Property Level Auth** | Strict Pydantic models; clients cannot set `role`, `TIMEOUT`, or `ESCALATED` | `test_s0_2_client_cannot_submit_checkin_timeout`, `test_m3_*` | Migrate remaining legacy dict responses to strict Pydantic models |
| **API4 Resource Consumption** | Idempotent SOS, cached Overpass/service POIs, 30-day location retention pruning | `test_s0_4_*`, `test_m3_location_retention_prunes_expired_points` | Run `k6` load test (`tests/load/k6_sos_load.js`) against dev server and record measured latency |
| **API5 BFLA** | `require_role(["OPERATOR", "ADMIN"])` and `require_role(["ADMIN"])` on triage, SOC, audit, prune, and simulation routes | `test_s0_2_*`, `test_m2_*`, `test_m3_*` | None in backend core |
| **API7 SSRF / Injection** | Prompt-injection & cross-user refusal before agent tools; localhost-only guard on attack-sim script; zero SQL string interpolation | `test_m6_eval_prompt_injection_refused` (12 cases), `test_m5_attack_sim_refuses_non_local_targets` | Test live Gemini API with prompt-injection suite once key is enabled |
| **API8 Security Misconfiguration** | Explicit CORS allowlist (no wildcard with credentials), PII-scrubbing log filter, `.env` untracked, `.pyc` untracked | `test_s0_3_*`, `test_s0_6_*`, `test_m1_pii_scrubber_*` | Rotate any real keys that existed in `12c12bb Initial commit` |

## 2. Known Limitations & Pre-Demo Checklist
- **Live Supabase DB:** Migration [20261227000100_m1_typed_schema_and_rls.sql](../database/migrations/20261227000100_m1_typed_schema_and_rls.sql) has **not** been pushed yet. Perform read-only live audit first.
- **Failed-login capture:** Free-tier Supabase Auth does not stream failed-login events to FastAPI (documented in `docs/THREAT_MODEL.md`).
- **ML honesty:** Shadow ML uses synthetic data only (`docs/MODEL_CARD.md`).
- **Windows DLL block:** SHAP `_cutils` is blocked locally by Windows Application Control; core backend and SOS boot cleanly via lazy imports.
- **Manual checks not yet executed:**
  - `k6` load test (tool not run yet; script prepared)
  - Physical Android device tests (airplane-mode SOS, Call 112/SMS fallback, battery drain, FCM push)
  - Native-speaker review of `ta`, `hi`, `te`, `ml`, `kn` critical safety strings
  - Merging milestone branches (`s0-stabilise` → `m8-hardening-demo`) and committing/stashing pre-existing mobile/dashboard WIP
