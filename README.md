# PataPlug

PataPlug is being rebuilt as a consumer platform for everyday payments and mobility in Kenya.

## Initial release

- **PataPlug Pay foundation:** account and wallet records, payment-intent and ledger schema, and API boundaries. Actual money movement must be connected to an appropriately licensed payment provider before launch.
- **PataPlug Move foundation:** ride discovery and booking workflow foundations. Live dispatch, driver verification, maps and location tracking are introduced in subsequent implementation steps.
- Shared identity, API conventions, auditability and modular service boundaries.

Shopping, food, courier, accommodation and other verticals are intentionally out of scope for the first release.

## Repository layout

- `frontend/` — React + TypeScript customer web application.
- `backend/` — FastAPI application and versioned API.
- `database/migrations/` — ordered PostgreSQL migrations.
- `docs/` — architecture and implementation notes.

## Local development

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API listens on `http://localhost:8000`. Health check: `/health`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Set `VITE_API_URL=http://localhost:8000` in `frontend/.env.local` if the API is not served from the same origin.

## Environment

See `backend/.env.example` and `frontend/.env.example`. Never commit credentials, payment secrets, database passwords or provider keys.

## Database

Apply SQL migrations in filename order to a PostgreSQL database. The application does not automatically mutate production schemas at startup.

## Important launch requirements

Payment processing, stored-value wallet operation, driver onboarding, transport dispatch, consumer protection, privacy and regulatory obligations must be reviewed and implemented before enabling real transactions or rides. The current code is a clean foundation, not a live payment or ride-hailing service.
