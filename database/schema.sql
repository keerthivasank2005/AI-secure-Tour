-- AI-SecureTour Supabase Schema with PostGIS & RLS
-- Run this in the Supabase SQL Editor

-- 1. Enable PostGIS for geospatial queries
CREATE EXTENSION IF NOT EXISTS postgis;

-- 2. Create Profiles Table (extends Supabase Auth)
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    role VARCHAR(50) DEFAULT 'TOURIST' CHECK (role IN ('TOURIST', 'OPERATOR', 'ADMIN')),
    full_name VARCHAR(255),
    phone_number VARCHAR(20),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Enable RLS for profiles
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Users can view their own profile" ON public.profiles FOR SELECT USING (auth.uid() = id);
CREATE POLICY "Operators can view all profiles" ON public.profiles FOR SELECT USING (
    EXISTS (SELECT 1 FROM public.profiles WHERE id = auth.uid() AND role IN ('OPERATOR', 'ADMIN'))
);

-- 3. Risk Zones Table (Polygons)
CREATE TABLE IF NOT EXISTS public.risk_zones (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    zone_type VARCHAR(50) NOT NULL CHECK (zone_type IN ('SAFE_HAVEN', 'WARNING', 'HIGH_RISK', 'CRITICAL_DANGER')),
    base_risk FLOAT NOT NULL,
    night_risk_multiplier FLOAT DEFAULT 1.0,
    description TEXT,
    geom geometry(Polygon, 4326) NOT NULL, -- PostGIS Polygon
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Enable RLS for risk_zones (Public read, Admin write)
ALTER TABLE public.risk_zones ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Anyone can view risk zones" ON public.risk_zones FOR SELECT USING (true);

-- 4. Emergencies / SOS Table
CREATE TABLE IF NOT EXISTS public.emergencies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.profiles(id),
    status VARCHAR(50) DEFAULT 'NEW' CHECK (status IN ('NEW', 'ACKNOWLEDGED', 'RESPONDING', 'RESOLVED', 'FALSE_ALARM')),
    emergency_type VARCHAR(100) NOT NULL,
    location geometry(Point, 4326) NOT NULL, -- PostGIS Point
    battery_level INT,
    trust_score FLOAT,
    device_fingerprint TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
    resolved_at TIMESTAMP WITH TIME ZONE
);

-- Enable RLS & Realtime for emergencies
ALTER TABLE public.emergencies ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Users can create emergencies" ON public.emergencies FOR INSERT WITH CHECK (auth.uid() = user_id);
CREATE POLICY "Users can view their own emergencies" ON public.emergencies FOR SELECT USING (auth.uid() = user_id);
CREATE POLICY "Operators can view all emergencies" ON public.emergencies FOR SELECT USING (
    EXISTS (SELECT 1 FROM public.profiles WHERE id = auth.uid() AND role IN ('OPERATOR', 'ADMIN'))
);
CREATE POLICY "Operators can update emergencies" ON public.emergencies FOR UPDATE USING (
    EXISTS (SELECT 1 FROM public.profiles WHERE id = auth.uid() AND role IN ('OPERATOR', 'ADMIN'))
);

-- 5. Realtime broadcasts
-- Tell Supabase to broadcast changes to emergencies
ALTER PUBLICATION supabase_realtime ADD TABLE public.emergencies;
