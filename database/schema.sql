-- PataPlug initial PostgreSQL foundation.
-- Apply through a migration process after DATABASE_URL is configured.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS service_categories (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  code VARCHAR(40) NOT NULL UNIQUE,
  name VARCHAR(120) NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public_business_listings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  display_name VARCHAR(180) NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  category_code VARCHAR(40) NOT NULL REFERENCES service_categories(code),
  county VARCHAR(100),
  town VARCHAR(120),
  address TEXT,
  latitude DOUBLE PRECISION,
  longitude DOUBLE PRECISION,
  contact_phone VARCHAR(40),
  public_status VARCHAR(24) NOT NULL DEFAULT 'pending',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_public_business_category ON public_business_listings(category_code);
CREATE INDEX IF NOT EXISTS idx_public_business_area ON public_business_listings(county, town);
