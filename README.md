# PataPlug

A modular multi-service platform. Each service has its own frontend module and FastAPI backend package; Supabase PostgreSQL stores platform data.

## Layout
- frontend/: React + Vite customer application
- backend/: FastAPI API, shared infrastructure and isolated service modules
- supabase/migrations/: versioned PostgreSQL migrations
- docs/: architecture and extension guide

Services: PDrive, PFood, PSend, PMart, PPay, PFix, PStay, PBook, PChat, PEvents, PHome, PWork, PLearn, PTravel, PHealth and Nenva.

See docs/ARCHITECTURE.md for setup and security notes. Never commit secrets.

## Production setup

### 1. Supabase database

Apply the SQL migrations in this order using the Supabase SQL Editor (or Supabase CLI). Do not skip the security migration:

1. `supabase/migrations/0002_platform_domain.sql`
2. `supabase/migrations/202612140001_initial_platform_schema.sql`
3. `supabase/migrations/202612140002_account_workflows.sql`
4. `supabase/migrations/202612140003_operational_workflows.sql`
5. `supabase/migrations/202612140004_payments_tracking_admin.sql`
6. `supabase/migrations/202612140005_order_payment_lifecycle.sql`
7. `supabase/migrations/202612140006_vendor_inventory.sql`
8. `supabase/migrations/202612140007_security_hardening.sql`
9. `supabase/migrations/202612140008_vendor_settlements.sql`

The SQL files are idempotent where practical, but inspect the Supabase migration history before re-running any migration on a database that already contains platform tables.

### 2. Render environment

Configure the API service with:
- `DATABASE_URL`: Supabase PostgreSQL connection string using the `postgresql+psycopg://` SQLAlchemy driver form.
- `SUPABASE_URL` and `SUPABASE_ANON_KEY`: project URL and public anon key used to validate user access tokens.
- `CORS_ORIGINS`: exact deployed frontend origin.
- `OPENROUTER_API_KEY` and `NENVA_MODEL`: Nenva AI provider access.
- `MPESA_ENV`: `sandbox` for testing, `production` only after Daraja production approval.
- `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`, `MPESA_SHORTCODE`, `MPESA_PASSKEY`: Safaricom Daraja credentials.
- `MPESA_CALLBACK_URL`: public API callback URL; the Blueprint defaults to `https://pataplug-api.onrender.com/api/v1/ppay/mpesa/callback`.

Never put provider secrets in frontend variables or commit them to GitHub. STK Push is not usable until valid Daraja credentials are configured and the callback endpoint is reachable.

### 3. First administrator

After the intended administrator has registered and their profile row exists, run this once in the Supabase SQL Editor, replacing the email with the administrator account:
```sql
update public.profiles p
set role = 'admin'
from auth.users u
where p.id = u.id and lower(u.email) = lower('YOUR_ADMIN_EMAIL');
```
The security migration prevents normal authenticated users from changing their own role. The Admin console is protected by the API role check.

### 4. Provider operations

Providers register through `/provider`. Administrators can activate or deactivate provider profiles from `/admin`. Drivers and couriers must share their location while working; customer tracking displays the latest received coordinate and event history. It is not continuous background GPS tracking when a provider closes the app.

### 5. No SMS

SMS providers, SMS credentials and SMS workflows are intentionally not included. Vendor settlement records are created after verified order payments; automatic Safaricom B2C disbursement is not enabled until the business has the required Daraja B2C approval and credentials.
