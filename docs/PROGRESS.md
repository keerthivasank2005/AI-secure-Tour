# Progress Log — AI-SecureTour

| Milestone | Branch | Status | Notes |
|---|---|---|---|
| **M0** Requirements & Design | `m0-architecture` | Done (`9d84675`) | Created `AGENTS.md`, `README.md`, and `docs/{SRS,ARCHITECTURE,DATA_MODEL,API,THREAT_MODEL,TEST_PLAN}.md`. Removed `.env` files from Git tracking. |
| **S0** Stabilise | `s0-stabilise` | Done (`300bd23`) | Lazy-loaded ML/SHAP (Windows DLL fix), protected routes with token-derived identity, removed hardcoded secrets/`$plain$`/wildcard CORS, SOS commits first + `Idempotency-Key`, fixed `p_sequence_name` & uppercase roles, untracked `.pyc`, retired legacy `frontend/`. `pytest`: 23 passed. |
| **M1** Supabase Schema, Auth, RLS | `m1-foundation` | Done (`f7f935f`) | Additive SQL migration written (awaiting live DB audit & approval before `db push`), `pgTAP` RLS tests, Supabase Auth JWT verification (`AUTH_MODE=supabase`), PII log filter, GitHub Actions CI. `pytest`: 27 passed. |
| **M2** SOS End to End | `m2-sos-e2e` | Done (`6cc8a70`, backend) | Strict status state machine (`NEW→ACKNOWLEDGED→RESPONDING→RESOLVED`), post-SOS `PATCH /emergency/{id}/type`, immutable `audit_logs` + admin view, `is_demo` flag, best-effort FCM dry-run outbox adapter. Mobile Drift queue & real-phone test pending. `pytest`: 30 passed. |
| **M3** Location & Check-ins | `m3-location-checkins` | Done (`ffe94fc`, backend) | Consent-gated location ingest, point-in-polygon zone `ENTER`/`EXIT` detection, server-side check-in timers & escalation, 30-day retention pruning. Real-phone battery test pending. `pytest`: 34 passed. |
| **M4** Safety Engine | `m4-safety-engine` | Done (`5b40b62`, backend/docs) | Transparent rule baseline (`rule_scorer.py`) with bands & reasons, reproducible labeled synthetic generator (`synthetic_data.py`), `docs/MODEL_CARD.md`. `pytest`: 38 passed. |
| **M5** Security & Integrity | `m5-security-integrity` | In progress (backend) | `gps_verification.py` (`UNVERIFIED` labeling, never "spoofing"), `scripts/simulate_local_security.py` (localhost-only guard), regression test proving low Emergency Trust never blocks/hides SOS. |
| **M6** Agent & 6 Languages | — | Pending | LangGraph + Gemini adapter, confirmation interrupts, fallback, 6 langs, ≥60 evals. |
| **M7** Unique Features | — | Pending | One branch per feature. |
| **M8** Hardening & Demo | — | Pending | OWASP review, k6 load test, accessibility, demo & report. |
