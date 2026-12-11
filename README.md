# PataPlug — Kenya-first services and commerce platform

PataPlug is a responsive marketplace for discovering local providers, products and services. The repository contains a React/Vite frontend and a FastAPI + SQLAlchemy backend backed by Supabase PostgreSQL.

## Current application journeys

- Customer/provider registration and sign-in.
- Marketplace discovery, categories, provider listings and search.
- Provider listing creation.
- Customer orders and service booking requests.
- Order and booking history.
- Basic messaging endpoints.
- M-Pesa Daraja STK Push (C2B), C2B PayBill confirmation capture and B2C payout initiation/result handling.
- Responsive desktop and mobile web layouts.

## Database and deployment

Run `supabase/migrations/0001_initial.sql` in the Supabase SQL editor. The API also creates SQLAlchemy tables at startup. Configure Render with the existing `render.yaml` Blueprint.

Backend environment:
- `DATABASE_URL`: Supabase PostgreSQL connection string. Use `postgresql+psycopg://` and `sslmode=require`.
- `JWT_SECRET`: long random secret.
- `CORS_ORIGINS`: comma-separated frontend origins.
- `MPESA_ENV`: `sandbox` or `production`.
- `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`.
- `MPESA_SHORTCODE`, `MPESA_PASSKEY`.
- `MPESA_TRANSACTION_TYPE`: normally `CustomerPayBillOnline` for a PayBill STK Push.
- `MPESA_STK_CALLBACK_URL`: public HTTPS URL ending in `/api/payments/mpesa/callback`.
- `MPESA_C2B_VALIDATION_URL`: public HTTPS URL ending in `/api/payments/mpesa/c2b/validation`.
- `MPESA_C2B_CONFIRMATION_URL`: public HTTPS URL ending in `/api/payments/mpesa/c2b/confirmation`.
- `MPESA_C2B_RESPONSE_TYPE`: normally `Completed`.
- `MPESA_B2C_SHORTCODE` (falls back to `MPESA_SHORTCODE`).
- `MPESA_B2C_INITIATOR_NAME`, `MPESA_B2C_SECURITY_CREDENTIAL`.
- `MPESA_B2C_RESULT_URL`: public HTTPS URL ending in `/api/payments/mpesa/b2c/result`.
- `MPESA_B2C_TIMEOUT_URL`: public HTTPS URL ending in `/api/payments/mpesa/b2c/timeout`.
- `MPESA_B2C_COMMAND_ID`: normally `BusinessPayment`.

Frontend environment:
- `VITE_API_URL`: API base URL including `/api`, for example `https://YOUR-API.onrender.com/api`.

Never put Daraja credentials, the security credential, database passwords or JWT secrets in frontend variables or source control. Use production credentials only after Daraja production access and callback URLs are configured.

## Daraja endpoints

- `POST /api/payments/mpesa/stk` — authenticated customer STK request.
- `POST /api/payments/mpesa/callback` — Safaricom STK result callback.
- `GET /api/payments/mpesa/status/{payment_id}` — payment status for its owner/admin.
- `POST /api/payments/mpesa/c2b/register` — admin-only C2B URL registration with Safaricom.
- `POST /api/payments/mpesa/c2b/validation` and `/confirmation` — Safaricom C2B callbacks.
- `POST /api/payments/mpesa/b2c` — admin-only B2C payout request.
- `POST /api/payments/mpesa/b2c/result` and `/timeout` — Safaricom B2C callbacks.

C2B order reconciliation uses the PayBill account reference `PP-{order_id}` and checks the confirmed amount against the order total. STK payments are reconciled from Safaricom's callback, not from the browser. B2C is restricted to admin accounts.

## Local development

Backend:
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
``

Frontend:
```bash
cd frontend
npm install
npm run dev
``

Set `DATABASE_URL`, `JWT_SECRET` and `VITE_API_URL` in the local environment before running.

## Admin setup

After creating a trusted account, promote it directly in the Supabase SQL editor:
```sql
update users set role='admin' where email='your-admin-email@example.com';
``

## Production-readiness notes

The application code provides the essential marketplace and payment flows, but a successful deployment and real-money payment readiness must be verified against the actual Render service, database schema, Daraja app credentials, shortcode permissions, callback registration and Safaricom test transactions. Also configure email verification, password reset, rate limits, operational monitoring, backups, privacy/terms and support procedures before public commercial launch.
