# PataPlug API
FastAPI API for account registration/login, provider profiles, service requests, payment checkout/callbacks, wallet ledger, Nenva AI and admin summaries.

Install: `pip install -r requirements.txt`; copy `.env.example` to `.env`; run `uvicorn app:app --reload`.

Production: use PostgreSQL, a unique JWT secret, HTTPS origins and provider secrets in Render environment variables. Configure Safaricom Daraja callback at `/api/payments/mpesa/callback`; configure Stripe webhook at `/api/payments/stripe/webhook` for `checkout.session.completed`. Keep payment methods in sandbox until provider onboarding and production credentials are approved. Do not mark a payment successful based on a browser redirect; only verified callbacks/webhooks update the ledger.

The API is an initial integrated platform backend. Before public launch add rate limiting, email/phone verification, password reset, admin bootstrap, KYC, payout/refund/dispute handling, idempotency and reconciliation jobs, audit logs, migrations, observability, security review and end-to-end tests.
