CREATE EXTENSION IF NOT EXISTS postgis;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'user_role') THEN
        CREATE TYPE user_role AS ENUM ('admin', 'consultant', 'landowner');
    ELSE
        IF NOT EXISTS (
            SELECT 1
            FROM pg_enum e
            JOIN pg_type t ON t.oid = e.enumtypid
            WHERE t.typname = 'user_role' AND e.enumlabel = 'admin'
        ) THEN
            ALTER TYPE user_role ADD VALUE 'admin';
        END IF;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'parcel_file_type') THEN
        CREATE TYPE parcel_file_type AS ENUM ('orthomosaic', 'ndvi', 'dem');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'land_health_status') THEN
        CREATE TYPE land_health_status AS ENUM ('Healthy', 'Moderate', 'At Risk');
    END IF;
END
$$;

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    role user_role NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS parcels (
    id UUID PRIMARY KEY,
    consultant_id UUID NOT NULL REFERENCES users(id),
    landowner_id UUID NOT NULL REFERENCES users(id),
    boundary geometry(Polygon, 4326) NOT NULL,
    centroid geometry(Point, 4326) NOT NULL,
    bbox geometry(Polygon, 4326) NOT NULL,
    area_sq_meters DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS parcel_files (
    id UUID PRIMARY KEY,
    parcel_id UUID NOT NULL REFERENCES parcels(id) ON DELETE CASCADE,
    type parcel_file_type NOT NULL,
    file_url TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS land_health (
    id UUID PRIMARY KEY,
    parcel_id UUID NOT NULL REFERENCES parcels(id) ON DELETE CASCADE,
    ndvi_score DOUBLE PRECISION NOT NULL,
    rainfall_score DOUBLE PRECISION NOT NULL,
    soil_score DOUBLE PRECISION NOT NULL,
    temperature_score DOUBLE PRECISION NOT NULL,
    total_score DOUBLE PRECISION NOT NULL,
    status land_health_status NOT NULL,
    confidence DOUBLE PRECISION NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS plant_zones (
    id UUID PRIMARY KEY,
    parcel_id UUID NOT NULL REFERENCES parcels(id) ON DELETE CASCADE,
    stressed_percent DOUBLE PRECISION NOT NULL,
    sparse_percent DOUBLE PRECISION NOT NULL,
    healthy_percent DOUBLE PRECISION NOT NULL,
    dense_percent DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS valuation (
    id UUID PRIMARY KEY,
    parcel_id UUID NOT NULL REFERENCES parcels(id) ON DELETE CASCADE,
    estimated_value_usd DOUBLE PRECISION NOT NULL,
    confidence DOUBLE PRECISION NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    method VARCHAR(120) NOT NULL DEFAULT 'heuristic_v1',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ndvi_timeseries (
    id UUID PRIMARY KEY,
    parcel_id UUID NOT NULL REFERENCES parcels(id) ON DELETE CASCADE,
    date DATE NOT NULL,
    ndvi_value DOUBLE PRECISION NOT NULL,
    source VARCHAR(50) NOT NULL DEFAULT 'earth_engine',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS environmental_data (
    id UUID PRIMARY KEY,
    parcel_id UUID NOT NULL REFERENCES parcels(id) ON DELETE CASCADE,
    rainfall_series JSONB NOT NULL,
    temperature_series JSONB NOT NULL,
    soil_ph DOUBLE PRECISION NOT NULL,
    soil_organic_carbon DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS predictions (
    id UUID PRIMARY KEY,
    parcel_id UUID NOT NULL REFERENCES parcels(id) ON DELETE CASCADE,
    forecast_ndvi JSONB NOT NULL,
    trend VARCHAR(50) NOT NULL,
    health_classification VARCHAR(50) NOT NULL,
    horizon_days INTEGER NOT NULL,
    model_version VARCHAR(120) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS land_value (
    id UUID PRIMARY KEY,
    parcel_id UUID NOT NULL REFERENCES parcels(id) ON DELETE CASCADE,
    value_score DOUBLE PRECISION NOT NULL,
    category VARCHAR(50) NOT NULL,
    explanation TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_parcels_boundary_gist ON parcels USING GIST (boundary);
CREATE INDEX IF NOT EXISTS idx_parcels_centroid_gist ON parcels USING GIST (centroid);
CREATE INDEX IF NOT EXISTS idx_parcels_landowner ON parcels (landowner_id);
CREATE INDEX IF NOT EXISTS idx_parcels_consultant ON parcels (consultant_id);
CREATE INDEX IF NOT EXISTS idx_land_health_parcel ON land_health (parcel_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_plant_zones_parcel ON plant_zones (parcel_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_valuation_parcel ON valuation (parcel_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ndvi_timeseries_parcel_date ON ndvi_timeseries (parcel_id, date DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_parcel ON predictions (parcel_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_land_value_parcel ON land_value (parcel_id, created_at DESC);

