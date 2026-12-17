# PataPlug architecture

## Product boundary for the first release

The first release is deliberately limited to two consumer needs:

1. **Pay:** a secure integration layer for payments and transaction records.
2. **Move:** a customer ride-request journey and the operational foundations needed for dispatch.

Food, shopping, courier, accommodation and home services are future modules, not part of the first release.

## System boundaries

- The frontend is a customer-facing React application.
- The FastAPI backend exposes versioned REST endpoints under `/api/v1`.
- PostgreSQL stores identity references, payment intents, append-only ledger records, ride requests and service regions.
- Payment providers are integrated behind a provider adapter. Never treat a client-side success screen as proof of payment; verify signed provider callbacks and reconcile provider statements.
- Ride dispatch is a separate module from payment processing. Driver onboarding, location permissions, safety and service-area operations are prerequisites for live rides.

## Financial safety

- Store monetary values as integer minor units (KES cents), not floating-point values.
- Use idempotency keys for payment creation.
- Verify provider callbacks and prevent duplicate posting.
- Keep an append-only ledger and reconcile it against the provider.
- Do not enable stored-value functionality or custody of customer funds without the required legal and regulatory review and licensed arrangements.

## Security baseline to implement before launch

- Verified phone/email authentication and secure session handling.
- Role-based access for customers, drivers, support and administrators.
- Rate limiting, audit logs, secret management and least-privilege access.
- Encryption in transit and appropriate protection at rest.
- Privacy notices, data retention controls and account deletion workflows.
- Driver identity, vehicle and document verification before dispatch.

## Deployment

The frontend and backend remain separate deployable services. Configure the frontend build from `frontend` with `npm ci && npm run build` and publish `frontend/dist`. Configure the API from `backend` with `pip install -r requirements.txt` and start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.

Set `VITE_API_URL` on the frontend and `FRONTEND_ORIGINS` on the API to the exact deployed frontend origin. Keep database and provider credentials in the backend environment only.
