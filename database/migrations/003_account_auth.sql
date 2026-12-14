-- Authentication fields for customer accounts. Admin credentials remain environment-only.
ALTER TABLE platform_users ADD COLUMN IF NOT EXISTS password_hash TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_platform_users_email_lower ON platform_users (LOWER(email)) WHERE email IS NOT NULL;
