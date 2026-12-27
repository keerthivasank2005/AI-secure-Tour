-- pgTAP RLS Isolation Tests for AI-SecureTour (M1)
-- Runs in GitHub Actions against an ephemeral PostgreSQL + PostGIS + pgTAP database.
-- Proves Tourist A cannot read/modify Tourist B's data or self-escalate role.

BEGIN;
SELECT plan(11);

-- Seed test users into auth.users and public.profiles
INSERT INTO auth.users (id, email) VALUES
    ('11111111-1111-1111-1111-111111111111', 'tourist-a@test.local'),
    ('22222222-2222-2222-2222-222222222222', 'tourist-b@test.local'),
    ('33333333-3333-3333-3333-333333333333', 'operator@test.local');

INSERT INTO public.profiles (id, role, full_name, preferred_language) VALUES
    ('11111111-1111-1111-1111-111111111111', 'TOURIST', 'Tourist A', 'en'),
    ('22222222-2222-2222-2222-222222222222', 'TOURIST', 'Tourist B', 'ta'),
    ('33333333-3333-3333-3333-333333333333', 'OPERATOR', 'Operator One', 'en');

INSERT INTO public.emergencies (id, user_id, idempotency_key, status, emergency_type) VALUES
    ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '11111111-1111-1111-1111-111111111111', 'idem-a', 'NEW', 'personal_safety'),
    ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', '22222222-2222-2222-2222-222222222222', 'idem-b', 'NEW', 'medical');

INSERT INTO public.location_history (user_id, location) VALUES
    ('22222222-2222-2222-2222-222222222222', ST_SetSRID(ST_MakePoint(80.25, 13.06), 4326));

INSERT INTO public.risk_scores (user_id, rule_score, band) VALUES
    ('22222222-2222-2222-2222-222222222222', 42.0, 'WARNING');

INSERT INTO public.security_events (event_type, severity) VALUES
    ('HONEYTOKEN_HIT', 'CRITICAL');

INSERT INTO public.audit_logs (actor_role, action, target_table, target_id) VALUES
    ('OPERATOR', 'VIEW_EMERGENCY', 'emergencies', 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb');

-- 1. Verify RLS is enabled on all core tables
SELECT is(
    (SELECT count(*)::int FROM pg_tables
     WHERE schemaname = 'public'
       AND tablename IN (
           'profiles', 'consent_records', 'devices', 'risk_zones',
           'location_history', 'zone_events', 'checkins', 'emergencies',
           'risk_scores', 'security_events', 'trust_assessments', 'audit_logs'
       )
       AND rowsecurity = true),
    12,
    'RLS is enabled on all 12 M1 tables'
);

-- Act as Tourist A
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claims', '{"sub":"11111111-1111-1111-1111-111111111111","role":"authenticated"}', true);

-- 2. Tourist A can view own profile only
SELECT is(
    (SELECT count(*)::int FROM public.profiles),
    1,
    'Tourist A sees only own profile'
);

-- 3. Tourist A cannot view Tourist B's emergency
SELECT is(
    (SELECT count(*)::int FROM public.emergencies WHERE user_id = '22222222-2222-2222-2222-222222222222'),
    0,
    'Tourist A cannot read Tourist B emergency'
);

-- 4. Tourist A sees own emergency
SELECT is(
    (SELECT count(*)::int FROM public.emergencies WHERE user_id = '11111111-1111-1111-1111-111111111111'),
    1,
    'Tourist A can read own emergency'
);

-- 5. Tourist A cannot read Tourist B's location history
SELECT is(
    (SELECT count(*)::int FROM public.location_history),
    0,
    'Tourist A cannot read Tourist B location history'
);

-- 6. Tourist A cannot read Tourist B's risk scores
SELECT is(
    (SELECT count(*)::int FROM public.risk_scores),
    0,
    'Tourist A cannot read Tourist B risk scores'
);

-- 7. Tourist A cannot read security_events
SELECT is(
    (SELECT count(*)::int FROM public.security_events),
    0,
    'Tourist A cannot read security_events'
);

-- 8. Tourist A cannot read audit_logs
SELECT is(
    (SELECT count(*)::int FROM public.audit_logs),
    0,
    'Tourist A cannot read audit_logs'
);

-- 9. Tourist A cannot escalate own role to ADMIN
SELECT throws_ok(
    $$ UPDATE public.profiles SET role = 'ADMIN' WHERE id = '11111111-1111-1111-1111-111111111111' $$,
    '42501',
    NULL,
    'Tourist A cannot self-escalate role to ADMIN'
);

-- Act as Operator
SELECT set_config('request.jwt.claims', '{"sub":"33333333-3333-3333-3333-333333333333","role":"authenticated"}', true);

-- 10. Operator can see both emergencies
SELECT is(
    (SELECT count(*)::int FROM public.emergencies),
    2,
    'Operator can view all emergencies'
);

-- 11. Operator cannot read admin-only audit_logs
SELECT is(
    (SELECT count(*)::int FROM public.audit_logs),
    0,
    'Operator cannot read admin-only audit_logs'
);

SELECT * FROM finish();
ROLLBACK;
