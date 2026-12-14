-- PataPlug shared platform foundation (additive migration).
-- Apply after the initial schema. No existing tables or data are dropped.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS platform_users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  phone_e164 VARCHAR(20) NOT NULL UNIQUE,
  display_name VARCHAR(160) NOT NULL,
  email VARCHAR(254),
  account_status VARCHAR(24) NOT NULL DEFAULT 'active'
    CHECK (account_status IN ('active','suspended','pending')),
  phone_verified_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_roles (
  user_id UUID NOT NULL REFERENCES platform_users(id) ON DELETE CASCADE,
  role VARCHAR(24) NOT NULL CHECK (role IN ('customer','provider','admin')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (user_id, role)
);

CREATE TABLE IF NOT EXISTS provider_profiles (
  user_id UUID PRIMARY KEY REFERENCES platform_users(id) ON DELETE CASCADE,
  public_name VARCHAR(160) NOT NULL,
  bio TEXT NOT NULL DEFAULT '',
  verification_status VARCHAR(24) NOT NULL DEFAULT 'pending'
    CHECK (verification_status IN ('pending','approved','rejected','suspended')),
  availability_status VARCHAR(24) NOT NULL DEFAULT 'offline'
    CHECK (availability_status IN ('offline','available','busy')),
  rating NUMERIC(3,2) CHECK (rating >= 0 AND rating <= 5),
  completed_jobs INTEGER NOT NULL DEFAULT 0 CHECK (completed_jobs >= 0),
  last_latitude DOUBLE PRECISION CHECK (last_latitude BETWEEN -90 AND 90),
  last_longitude DOUBLE PRECISION CHECK (last_longitude BETWEEN -180 AND 180),
  location_updated_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_provider_profiles_match
  ON provider_profiles(verification_status, availability_status);

CREATE TABLE IF NOT EXISTS provider_offerings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  provider_user_id UUID NOT NULL REFERENCES provider_profiles(user_id) ON DELETE CASCADE,
  service_code VARCHAR(40) NOT NULL REFERENCES service_categories(code),
  title VARCHAR(160) NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  base_price_minor BIGINT CHECK (base_price_minor >= 0),
  currency CHAR(3) NOT NULL DEFAULT 'KES',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(provider_user_id, service_code, title)
);

CREATE INDEX IF NOT EXISTS idx_provider_offerings_service
  ON provider_offerings(service_code, is_active);

CREATE TABLE IF NOT EXISTS service_requests (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  reference VARCHAR(24) NOT NULL UNIQUE DEFAULT ('PP-' || upper(substr(encode(gen_random_bytes(8),'hex'),1,12))),
  customer_user_id UUID NOT NULL REFERENCES platform_users(id),
  service_code VARCHAR(40) NOT NULL REFERENCES service_categories(code),
  request_data JSONB NOT NULL DEFAULT '{}'::jsonb,
  pickup_label TEXT,
  pickup_latitude DOUBLE PRECISION CHECK (pickup_latitude BETWEEN -90 AND 90),
  pickup_longitude DOUBLE PRECISION CHECK (pickup_longitude BETWEEN -180 AND 180),
  destination_label TEXT,
  destination_latitude DOUBLE PRECISION CHECK (destination_latitude BETWEEN -90 AND 90),
  destination_longitude DOUBLE PRECISION CHECK (destination_longitude BETWEEN -180 AND 180),
  requested_for TIMESTAMPTZ,
  status VARCHAR(24) NOT NULL DEFAULT 'searching'
    CHECK (status IN ('draft','searching','offered','accepted','arriving','in_progress','completed','cancelled','expired','disputed')),
  assigned_provider_user_id UUID REFERENCES provider_profiles(user_id),
  quoted_amount_minor BIGINT CHECK (quoted_amount_minor >= 0),
  final_amount_minor BIGINT CHECK (final_amount_minor >= 0),
  currency CHAR(3) NOT NULL DEFAULT 'KES',
  idempotency_key VARCHAR(100),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  completed_at TIMESTAMPTZ,
  UNIQUE(customer_user_id, idempotency_key)
);

CREATE INDEX IF NOT EXISTS idx_requests_customer ON service_requests(customer_user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_requests_provider ON service_requests(assigned_provider_user_id, status);
CREATE INDEX IF NOT EXISTS idx_requests_service_status ON service_requests(service_code, status, created_at DESC);

CREATE TABLE IF NOT EXISTS request_offers (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id UUID NOT NULL REFERENCES service_requests(id) ON DELETE CASCADE,
  provider_user_id UUID NOT NULL REFERENCES provider_profiles(user_id),
  estimated_arrival_minutes INTEGER CHECK (estimated_arrival_minutes >= 0),
  quoted_amount_minor BIGINT CHECK (quoted_amount_minor >= 0),
  offer_status VARCHAR(20) NOT NULL DEFAULT 'pending'
    CHECK (offer_status IN ('pending','accepted','rejected','expired','withdrawn')),
  expires_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(request_id, provider_user_id)
);

CREATE INDEX IF NOT EXISTS idx_request_offers_provider ON request_offers(provider_user_id, offer_status);

CREATE TABLE IF NOT EXISTS request_status_events (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id UUID NOT NULL REFERENCES service_requests(id) ON DELETE CASCADE,
  actor_user_id UUID REFERENCES platform_users(id),
  from_status VARCHAR(24),
  to_status VARCHAR(24) NOT NULL,
  note TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_request_events_timeline ON request_status_events(request_id, created_at);

-- Ledger is append-only by convention; balances must be derived from posted entries.
CREATE TABLE IF NOT EXISTS ppay_wallets (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_user_id UUID NOT NULL UNIQUE REFERENCES platform_users(id),
  currency CHAR(3) NOT NULL DEFAULT 'KES',
  wallet_status VARCHAR(20) NOT NULL DEFAULT 'pending'
    CHECK (wallet_status IN ('pending','active','frozen','closed')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ppay_ledger_entries (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  wallet_id UUID NOT NULL REFERENCES ppay_wallets(id),
  request_id UUID REFERENCES service_requests(id),
  entry_type VARCHAR(24) NOT NULL
    CHECK (entry_type IN ('deposit','reservation','capture','release','refund','payout','adjustment')),
  direction VARCHAR(6) NOT NULL CHECK (direction IN ('credit','debit')),
  amount_minor BIGINT NOT NULL CHECK (amount_minor > 0),
  currency CHAR(3) NOT NULL DEFAULT 'KES',
  external_reference VARCHAR(120),
  idempotency_key VARCHAR(120) NOT NULL UNIQUE,
  entry_status VARCHAR(16) NOT NULL DEFAULT 'pending'
    CHECK (entry_status IN ('pending','posted','reversed','failed')),
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  posted_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_ppay_ledger_wallet ON ppay_ledger_entries(wallet_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ppay_ledger_request ON ppay_ledger_entries(request_id);

CREATE TABLE IF NOT EXISTS ppay_payment_events (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  provider VARCHAR(40) NOT NULL,
  external_event_id VARCHAR(160) NOT NULL,
  event_type VARCHAR(60) NOT NULL,
  processing_status VARCHAR(16) NOT NULL DEFAULT 'received'
    CHECK (processing_status IN ('received','processed','ignored','failed')),
  payload JSONB NOT NULL DEFAULT '{}'::jsonb,
  received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  processed_at TIMESTAMPTZ,
  UNIQUE(provider, external_event_id)
);

CREATE TABLE IF NOT EXISTS platform_messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id UUID REFERENCES service_requests(id) ON DELETE SET NULL,
  sender_user_id UUID NOT NULL REFERENCES platform_users(id),
  recipient_user_id UUID NOT NULL REFERENCES platform_users(id),
  body TEXT NOT NULL CHECK (length(body) BETWEEN 1 AND 5000),
  read_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_messages_inbox ON platform_messages(recipient_user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS service_reviews (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id UUID NOT NULL UNIQUE REFERENCES service_requests(id),
  reviewer_user_id UUID NOT NULL REFERENCES platform_users(id),
  provider_user_id UUID NOT NULL REFERENCES provider_profiles(user_id),
  rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
  review_text TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS admin_audit_events (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  admin_user_id UUID REFERENCES platform_users(id),
  action VARCHAR(100) NOT NULL,
  entity_type VARCHAR(60) NOT NULL,
  entity_id UUID,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
