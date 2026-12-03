CREATE TABLE IF NOT EXISTS public.sensor_readings (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sensor_id TEXT NOT NULL,
    zone_id TEXT NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    temperature DOUBLE PRECISION NOT NULL,
    humidity DOUBLE PRECISION NOT NULL,
    soil_moisture DOUBLE PRECISION NOT NULL,
    leaf_wetness DOUBLE PRECISION NOT NULL,
    co2 DOUBLE PRECISION NOT NULL,
    severity TEXT NOT NULL,
    issue_count INTEGER NOT NULL,
    issues JSONB NOT NULL,
    UNIQUE(sensor_id, zone_id, timestamp)
);

CREATE TABLE IF NOT EXISTS public.alerts (
    id UUID PRIMARY KEY,
    zone_id TEXT NOT NULL,
    parameter TEXT NOT NULL,
    condition TEXT NOT NULL,
    message TEXT NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    severity TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    resolved_at TIMESTAMPTZ,
    normal_readings INTEGER DEFAULT 0,
    last_reading_timestamp TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS public.inspections (
    id UUID PRIMARY KEY,
    zone_id TEXT NOT NULL,
    status TEXT NOT NULL,
    image_path TEXT,
    detections JSONB,
    recommendations JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_sensor_zone_timestamp
ON public.sensor_readings(zone_id, timestamp DESC);

ALTER TABLE public.sensor_readings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.alerts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.inspections ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.sensor_readings,
public.alerts, public.inspections FROM anon, authenticated;

GRANT SELECT, INSERT, UPDATE ON public.sensor_readings,
public.alerts, public.inspections TO service_role;

GRANT USAGE, SELECT ON SEQUENCE
public.sensor_readings_id_seq TO service_role;