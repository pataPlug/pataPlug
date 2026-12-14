# PataPlug

PataPlug is a Kenya-first marketplace for discovering local professionals, services and products. It includes customer journeys, provider workspace, admin controls, messaging, reviews, location discovery and Safaricom Daraja payment workflows. The responsive web app supports phone and desktop layouts.

## Product features

### Customers
- Register and sign in with email and password.
- Search services and products by keyword and category.
- Find providers around a current location when providers have saved map coordinates.
- View provider listings and ratings.
- Send and receive messages with providers.
- Request service bookings and place product orders.
- Pay an order through M-Pesa STK Push and see server-confirmed payment status.
- Review a listing after a completed order or booking.

### Providers
- Create and manage service or product listings.
- Maintain a public business profile with contact details, address, website and coordinates.
- Use browser geolocation to save a map pin.
- Receive customer messages, orders and bookings.
- Update order and booking status.

### Administrators
- Platform overview and activity counts.
- Enable/disable accounts and change account roles.
- Hide/restore listings.
- Review order records and STK/C2B/B2C payment records.
- Register C2B callback URLs with Safaricom.
- Submit B2C payout requests and view callback results.

### Maps
- Open a listing location in Google Maps.
- Explore nearby listings using provider latitude/longitude and the browser's location permission.
- Embedded OpenStreetMap view is used for the nearby map panel. Providers must save correct coordinates for accurate nearby results. Location is optional and is not collected until the user explicitly selects the location action.

## Stack and deployment

- Frontend: React + Vite.
- API: FastAPI + SQLAlchemy.
- Database: Supabase PostgreSQL.
- Payments: Safaricom Daraja STK Push, C2B callbacks and B2C payouts.
- Hosting: Render using `render.yaml`.

### Database setup

Run the migrations in order in the Supabase SQL editor:

1. `supabase/migrations/0001_initial.sql`
2. `supabase/migrations/0002_full_mvp.sql`
3. `supabase/migrations/0003_ride_hailing.sql`

The second migration adds user/listing map fields, provider profiles, message read receipts and verified review records. The API creates its Daraja payment tables on startup. Do not skip migrations on an existing database.

### Backend environment variables

- `DATABASE_URL`: Supabase PostgreSQL connection string. Use the Session Pooler or another connection string reachable from Render; SQLAlchemy is configured to use psycopg 3.
- `JWT_SECRET`: long random secret.
- `CORS_ORIGINS`: comma-separated allowed frontend origins, e.g. `https://YOUR-FRONTEND.onrender.com`.
- `MPESA_ENV`: `sandbox` or `production`.
- `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`.
- `MPESA_SHORTCODE`, `MPESA_PASSKEY`.
- `MPESA_TRANSACTION_TYPE`: normally `CustomerPayBillOnline` for PayBill STK Push.
- `MPESA_STK_CALLBACK_URL`: public HTTPS URL ending in `/api/payments/mpesa/callback`.
- `MPESA_C2B_VALIDATION_URL`: public HTTPS URL ending in `/api/payments/mpesa/c2b/validation`.
- `MPESA_C2B_CONFIRMATION_URL`: public HTTPS URL ending in `/api/payments/mpesa/c2b/confirmation`.
- `MPESA_C2B_RESPONSE_TYPE`: normally `Completed`.
- `MPESA_B2C_SHORTCODE` (falls back to `MPESA_SHORTCODE`).
- `MPESA_B2C_INITIATOR_NAME`, `MPESA_B2C_SECURITY_CREDENTIAL`.
- `MPESA_B2C_RESULT_URL`: public HTTPS URL ending in `/api/payments/mpesa/b2c/result`.
- `MPESA_B2C_TIMEOUT_URL`: public HTTPS URL ending in `/api/payments/mpesa/b2c/timeout`.
- `MPESA_B2C_COMMAND_ID`: normally `BusinessPayment`.

Keep all credentials and security credentials in Render backend environment variables only. Never expose them as `VITE_*` variables or commit them to Git.

### Frontend environment

- `VITE_API_URL`: API base URL, e.g. `https://YOUR-API.onrender.com/api`. The frontend normalizes the `/api` suffix automatically if omitted.

### Admin account setup

Create a normal account first, then promote the intended administrator using the Supabase SQL editor. The admin control centre is available at the frontend URL followed by `/admin` (for example, `https://YOUR-FRONTEND.onrender.com/admin`). Sign in with the promoted account; the admin dashboard is not publicly accessible. To promote the intended account:

```sql
update public.users set role='admin' where email='YOUR_ADMIN_EMAIL';
```

Do not expose admin registration publicly.

## API outline

- `/api/auth/register`, `/api/auth/login`, `/api/auth/me`
- `/api/listings`, `/api/listings/mine`, `/api/listings/{id}/reviews`
- `/api/providers/{id}`, `/api/provider/profile`
- `/api/orders`, `/api/bookings`
- `/api/rides`, `/api/rides/estimate`, `/api/rides/mine`
- `/api/rides/drivers/register`, `/api/rides/drivers/apply`, `/api/rides/drivers/availability`, `/api/rides/drivers/location`, `/api/rides/available`
- `/api/rides/{id}/accept`, `/api/rides/{id}/status`, `/api/rides/{id}/cash-collected`
- `/api/rides/admin/drivers`, `/api/rides/admin/drivers/{user_id}/verification`
- `/api/messages`, `/api/messages/{peer_id}`
- `/api/reviews`
- `/api/admin/overview`, `/api/admin/users`, `/api/admin/listings`, `/api/admin/orders`, `/api/admin/payments`
- `/api/payments/mpesa/stk`, `/callback`, `/status/{id}`, `/c2b/register`, `/c2b/validation`, `/c2b/confirmation`, `/b2c`, `/b2c/result`, `/b2c/timeout`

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

Set environment variables before running either service.

## Payment and launch safety

Payment requests are not treated as paid until the relevant Safaricom callback confirms them. B2C submissions remain pending until Safaricom sends a result or timeout callback. C2B confirmations are recorded idempotently by transaction receipt. Before accepting live customer funds, run end-to-end sandbox and then low-value production tests for STK, C2B and B2C; verify the shortcode, command IDs, callback URLs, Daraja permissions, account references, reconciliation and refunds/chargeback procedures with Safaricom. A successful API response to a payout request is not proof the recipient received funds.

The repository includes the core MVP workflows, but production readiness also depends on applying the database migrations, configuring the correct Render environment values, testing the live deployment and payment callbacks, setting up monitoring/backups, and completing legal/privacy/support processes.


## Ride-hailing and driver onboarding

PataPlug includes a separate ride-hailing workflow at `/rides` and a driver workspace at `/driver`.

### Passenger flow
- Create/sign in to a PataPlug customer account.
- Set pickup using browser GPS or search for a Kenyan place/landmark.
- Search for a destination and select a vehicle: boda boda, tuk-tuk, car or van.
- View a distance-based fare estimate and request the ride.
- Nearby approved drivers using the matching vehicle category can see the request and accept it.
- Follow ride status updates (requested, accepted, arriving, in progress, completed or cancelled), view assigned driver/vehicle details and call the driver.

### Driver flow
- Register with contact details, vehicle details, registration plate, county and driving-licence number, or apply using an existing customer account.
- New applications are pending by default. Drivers cannot go online or accept trips until an administrator approves them.
- Approved drivers share browser GPS while online, receive nearby matching ride requests, accept one active trip at a time and update trip progress.
- The driver workspace includes trip completion and explicit cash-collection confirmation.

### Admin and launch requirements
- Sign in as an administrator and open `/driver` to review driver applications and approve/reject them.
- Ride fare estimates use code defaults by vehicle type and straight-line GPS distance. They are estimates, not guaranteed road-route quotes; tune fare rules and validate them with local drivers before launch.
- Cash is the enabled ride payment method. The existing M-Pesa checkout is wired to marketplace orders, not ride records; do not advertise ride M-Pesa as available until a ride-specific STK/callback and reconciliation flow has been implemented and tested.
- Browser GPS requires HTTPS and explicit user permission. Driver availability and ride matching require location permission.
- Before public launch, test the full customer/driver/admin lifecycle using separate test accounts, verify the driver approval process, validate fare settings, add support/escalation procedures and complete applicable transport, insurance, safety, privacy and regulatory checks.
