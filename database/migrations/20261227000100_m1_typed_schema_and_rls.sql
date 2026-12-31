-- AI-SecureTour M1 Additive Schema Migration (Typed Relational + PostGIS + RLS)
-- SAFE / ADDITIVE: Does NOT drop, reset, or modify legacy public.backend_records.
-- Review this SQL carefully and run the read-only live audit before `npx supabase db push`.

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS postgis;

-- 1. Profiles (extends Supabase Auth users)
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL DEFAULT 'TOURIST'
        CHECK (role IN ('TOURIST', 'OPERATOR', 'ADMIN')),
    full_name VARCHAR(255),
    phone_e164 VARCHAR(20),
    preferred_language VARCHAR(5) NOT NULL DEFAULT 'en'
        CHECK (preferred_language IN ('en', 'ta', 'hi', 'te', 'ml', 'kn')),
    medical_summary TEXT,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- Ensure columns exist if profiles already existed from legacy schema.sql
ALTER TABLE public.profiles
    ADD COLUMN IF NOT EXISTS preferred_language VARCHAR(5) NOT NULL DEFAULT 'en',
    ADD COLUMN IF NOT EXISTS phone_e164 VARCHAR(20),
    ADD COLUMN IF NOT EXISTS medical_summary TEXT,
    ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ;

-- Security definer role lookup (avoids RLS infinite recursion; fixed search_path)
CREATE OR REPLACE FUNCTION public.get_user_role()
RETURNS TEXT
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT role FROM public.profiles WHERE id = auth.uid();
$$;

REVOKE ALL ON FUNCTION public.get_user_role() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_user_role() TO authenticated, service_role;

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users can view their own profile" ON public.profiles;
CREATE POLICY "Users can view their own profile"
    ON public.profiles FOR SELECT
    USING (auth.uid() = id);

DROP POLICY IF EXISTS "Operators can view all profiles" ON public.profiles;
CREATE POLICY "Operators can view all profiles"
    ON public.profiles FOR SELECT
    USING (public.get_user_role() IN ('OPERATOR', 'ADMIN'));

DROP POLICY IF EXISTS "Users can update own non-role profile fields" ON public.profiles;
CREATE POLICY "Users can update own non-role profile fields"
    ON public.profiles FOR UPDATE
    USING (auth.uid() = id)
    WITH CHECK (
        auth.uid() = id
        AND role = public.get_user_role()
    );

DROP POLICY IF EXISTS "Admins can update any profile" ON public.profiles;
CREATE POLICY "Admins can update any profile"
    ON public.profiles FOR UPDATE
    USING (public.get_user_role() = 'ADMIN')
    WITH CHECK (public.get_user_role() = 'ADMIN');

-- 2. Consent Ledger (append-only)
CREATE TABLE IF NOT EXISTS public.consent_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    purpose VARCHAR(40) NOT NULL
        CHECK (purpose IN ('exact_location', 'medical_info', 'route_history', 'device_telemetry')),
    granted BOOLEAN NOT NULL,
    policy_version VARCHAR(32) NOT NULL DEFAULT '1.0',
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS consent_records_user_idx
    ON public.consent_records (user_id, recorded_at DESC);

ALTER TABLE public.consent_records ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users read own consents" ON public.consent_records;
CREATE POLICY "Users read own consents"
    ON public.consent_records FOR SELECT
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users insert own consents" ON public.consent_records;
CREATE POLICY "Users insert own consents"
    ON public.consent_records FOR INSERT
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Operators read consents" ON public.consent_records;
CREATE POLICY "Operators read consents"
    ON public.consent_records FOR SELECT
    USING (public.get_user_role() IN ('OPERATOR', 'ADMIN'));

-- 3. Devices (FCM push tokens & hashed fingerprint)
CREATE TABLE IF NOT EXISTS public.devices (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    fcm_token TEXT,
    platform VARCHAR(20) NOT NULL CHECK (platform IN ('android', 'ios', 'web')),
    app_version VARCHAR(32),
    device_fingerprint_hash TEXT,
    is_active BOOLEAN NOT NULL DEFAULT true,
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS devices_user_idx ON public.devices (user_id);

ALTER TABLE public.devices ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users manage own devices" ON public.devices;
CREATE POLICY "Users manage own devices"
    ON public.devices FOR ALL
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

-- 4. Risk Zones (PostGIS Polygons)
CREATE TABLE IF NOT EXISTS public.risk_zones (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    zone_type VARCHAR(50) NOT NULL
        CHECK (zone_type IN ('SAFE_HAVEN', 'WARNING', 'HIGH_RISK', 'CRITICAL_DANGER')),
    base_risk DOUBLE PRECISION NOT NULL CHECK (base_risk >= 0 AND base_risk <= 100),
    night_risk_multiplier DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    description TEXT,
    geom geometry(Polygon, 4326) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS risk_zones_geom_gix ON public.risk_zones USING GIST (geom);

ALTER TABLE public.risk_zones ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Anyone can view risk zones" ON public.risk_zones;
DROP POLICY IF EXISTS "Authenticated can view risk zones" ON public.risk_zones;
CREATE POLICY "Authenticated can view risk zones"
    ON public.risk_zones FOR SELECT
    USING (auth.role() IN ('anon', 'authenticated', 'service_role'));

DROP POLICY IF EXISTS "Admins manage risk zones" ON public.risk_zones;
CREATE POLICY "Admins manage risk zones"
    ON public.risk_zones FOR ALL
    USING (public.get_user_role() = 'ADMIN')
    WITH CHECK (public.get_user_role() = 'ADMIN');

-- 5. Location History (consent-gated, 30-day retention target)
CREATE TABLE IF NOT EXISTS public.location_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    location geometry(Point, 4326) NOT NULL,
    accuracy_m DOUBLE PRECISION,
    speed_mps DOUBLE PRECISION,
    is_mock_reported BOOLEAN NOT NULL DEFAULT false,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    expires_at TIMESTAMPTZ NOT NULL DEFAULT (timezone('utc'::text, now()) + interval '30 days')
);

CREATE INDEX IF NOT EXISTS location_history_user_time_idx
    ON public.location_history (user_id, recorded_at DESC);
CREATE INDEX IF NOT EXISTS location_history_geom_gix
    ON public.location_history USING GIST (location);
CREATE INDEX IF NOT EXISTS location_history_expires_idx
    ON public.location_history (expires_at);

ALTER TABLE public.location_history ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users read own location history" ON public.location_history;
CREATE POLICY "Users read own location history"
    ON public.location_history FOR SELECT
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users insert own location history" ON public.location_history;
CREATE POLICY "Users insert own location history"
    ON public.location_history FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- 6. Zone Entry / Exit Events
CREATE TABLE IF NOT EXISTS public.zone_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    zone_id UUID NOT NULL REFERENCES public.risk_zones(id) ON DELETE CASCADE,
    event_type VARCHAR(10) NOT NULL CHECK (event_type IN ('ENTER', 'EXIT')),
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS zone_events_user_idx
    ON public.zone_events (user_id, occurred_at DESC);

ALTER TABLE public.zone_events ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users read own zone events" ON public.zone_events;
CREATE POLICY "Users read own zone events"
    ON public.zone_events FOR SELECT
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Operators read zone events" ON public.zone_events;
CREATE POLICY "Operators read zone events"
    ON public.zone_events FOR SELECT
    USING (public.get_user_role() IN ('OPERATOR', 'ADMIN'));

-- 7. Server-Side Check-In Timers
CREATE TABLE IF NOT EXISTS public.checkins (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    trigger_reason VARCHAR(100) NOT NULL DEFAULT 'MANUAL',
    status VARCHAR(25) NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'CONFIRMED_SAFE', 'NEED_HELP', 'ESCALATED', 'CANCELLED')),
    due_at TIMESTAMPTZ NOT NULL,
    procrastinate_job_id BIGINT,
    responded_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS checkins_user_idx ON public.checkins (user_id, created_at DESC);

ALTER TABLE public.checkins ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users read own checkins" ON public.checkins;
CREATE POLICY "Users read own checkins"
    ON public.checkins FOR SELECT
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users insert own checkins" ON public.checkins;
CREATE POLICY "Users insert own checkins"
    ON public.checkins FOR INSERT
    WITH CHECK (auth.uid() = user_id AND status = 'PENDING');

DROP POLICY IF EXISTS "Users respond safely to own checkins" ON public.checkins;
CREATE POLICY "Users respond safely to own checkins"
    ON public.checkins FOR UPDATE
    USING (auth.uid() = user_id)
    WITH CHECK (
        auth.uid() = user_id
        AND status IN ('CONFIRMED_SAFE', 'NEED_HELP', 'CANCELLED')
    );

DROP POLICY IF EXISTS "Operators read escalated checkins" ON public.checkins;
CREATE POLICY "Operators read escalated checkins"
    ON public.checkins FOR SELECT
    USING (public.get_user_role() IN ('OPERATOR', 'ADMIN'));

-- 8. Emergencies / SOS (core safety-critical table)
CREATE TABLE IF NOT EXISTS public.emergencies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id),
    idempotency_key TEXT UNIQUE,
    status VARCHAR(30) NOT NULL DEFAULT 'NEW'
        CHECK (status IN ('NEW', 'ACKNOWLEDGED', 'RESPONDING', 'RESOLVED', 'CANCELLED_BY_USER', 'FALSE_ALARM')),
    emergency_type VARCHAR(100) NOT NULL DEFAULT 'unspecified',
    location geometry(Point, 4326),
    location_source VARCHAR(30),
    battery_level INT,
    is_demo BOOLEAN NOT NULL DEFAULT false,
    consented_scopes JSONB NOT NULL DEFAULT '{}'::jsonb,
    assigned_operator_id UUID REFERENCES public.profiles(id),
    operator_notes TEXT,
    trust_score DOUBLE PRECISION,
    device_fingerprint TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    resolved_at TIMESTAMPTZ
);

ALTER TABLE public.emergencies
    ADD COLUMN IF NOT EXISTS idempotency_key TEXT,
    ADD COLUMN IF NOT EXISTS location_source VARCHAR(30),
    ADD COLUMN IF NOT EXISTS is_demo BOOLEAN NOT NULL DEFAULT false,
    ADD COLUMN IF NOT EXISTS consented_scopes JSONB NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS assigned_operator_id UUID REFERENCES public.profiles(id),
    ADD COLUMN IF NOT EXISTS operator_notes TEXT,
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now());

CREATE UNIQUE INDEX IF NOT EXISTS emergencies_idempotency_key_uidx
    ON public.emergencies (idempotency_key)
    WHERE idempotency_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS emergencies_user_idx ON public.emergencies (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS emergencies_status_idx ON public.emergencies (status, created_at DESC);
CREATE INDEX IF NOT EXISTS emergencies_location_gix ON public.emergencies USING GIST (location);

ALTER TABLE public.emergencies ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users can create emergencies" ON public.emergencies;
CREATE POLICY "Users can create emergencies"
    ON public.emergencies FOR INSERT
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "Users can view their own emergencies" ON public.emergencies;
CREATE POLICY "Users can view their own emergencies"
    ON public.emergencies FOR SELECT
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Operators can view all emergencies" ON public.emergencies;
CREATE POLICY "Operators can view all emergencies"
    ON public.emergencies FOR SELECT
    USING (public.get_user_role() IN ('OPERATOR', 'ADMIN'));

DROP POLICY IF EXISTS "Operators can update emergencies" ON public.emergencies;
CREATE POLICY "Operators can update emergencies"
    ON public.emergencies FOR UPDATE
    USING (public.get_user_role() IN ('OPERATOR', 'ADMIN'))
    WITH CHECK (public.get_user_role() IN ('OPERATOR', 'ADMIN'));

-- 9. Safety Risk Scores (separate from Security & Trust)
CREATE TABLE IF NOT EXISTS public.risk_scores (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    rule_score DOUBLE PRECISION NOT NULL CHECK (rule_score >= 0 AND rule_score <= 100),
    band VARCHAR(20) NOT NULL CHECK (band IN ('SAFE', 'WARNING', 'HIGH_RISK', 'CRITICAL')),
    reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    shadow_ml_score DOUBLE PRECISION,
    shadow_model_version VARCHAR(64),
    is_synthetic_eval BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS risk_scores_user_idx ON public.risk_scores (user_id, created_at DESC);

ALTER TABLE public.risk_scores ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users read own risk scores" ON public.risk_scores;
CREATE POLICY "Users read own risk scores"
    ON public.risk_scores FOR SELECT
    USING (auth.uid() = user_id);

DROP POLICY IF EXISTS "Operators read risk scores" ON public.risk_scores;
CREATE POLICY "Operators read risk scores"
    ON public.risk_scores FOR SELECT
    USING (public.get_user_role() IN ('OPERATOR', 'ADMIN'));

-- 10. Security Events (SOC / Admin only — never exposed to tourists)
CREATE TABLE IF NOT EXISTS public.security_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    ip_hash TEXT,
    event_type VARCHAR(60) NOT NULL,
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS security_events_time_idx ON public.security_events (created_at DESC);

ALTER TABLE public.security_events ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Operators and admins read security events" ON public.security_events;
CREATE POLICY "Operators and admins read security events"
    ON public.security_events FOR SELECT
    USING (public.get_user_role() IN ('OPERATOR', 'ADMIN'));

-- 11. Emergency Trust Assessments (Operator advisory only; anomalies labeled UNVERIFIED)
CREATE TABLE IF NOT EXISTS public.trust_assessments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    emergency_id UUID REFERENCES public.emergencies(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    gps_integrity_score DOUBLE PRECISION NOT NULL CHECK (gps_integrity_score >= 0 AND gps_integrity_score <= 100),
    device_signal_score DOUBLE PRECISION NOT NULL CHECK (device_signal_score >= 0 AND device_signal_score <= 100),
    session_reliability_score DOUBLE PRECISION NOT NULL CHECK (session_reliability_score >= 0 AND session_reliability_score <= 100),
    trust_score DOUBLE PRECISION NOT NULL CHECK (trust_score >= 0 AND trust_score <= 100),
    verification_state VARCHAR(20) NOT NULL CHECK (verification_state IN ('VERIFIED', 'UNVERIFIED')),
    reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

ALTER TABLE public.trust_assessments ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Operators and admins read trust assessments" ON public.trust_assessments;
CREATE POLICY "Operators and admins read trust assessments"
    ON public.trust_assessments FOR SELECT
    USING (public.get_user_role() IN ('OPERATOR', 'ADMIN'));

-- 12. Immutable Audit Logs (append-only via service role)
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    actor_role VARCHAR(20),
    action VARCHAR(80) NOT NULL,
    target_table VARCHAR(64) NOT NULL,
    target_id TEXT,
    reason TEXT,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS audit_logs_time_idx ON public.audit_logs (occurred_at DESC);

ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Admins read audit logs" ON public.audit_logs;
CREATE POLICY "Admins read audit logs"
    ON public.audit_logs FOR SELECT
    USING (public.get_user_role() = 'ADMIN');
