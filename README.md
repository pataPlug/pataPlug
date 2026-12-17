# PataPlug

A clean, Kenya-first everyday platform: **Pay · Move · Commerce**. Built as a new application in this repository.

## Stack
- Customer and operational workspaces: React, TypeScript, Vite.
- API: FastAPI, SQLAlchemy, PostgreSQL (SQLite for local development).
- Database schema: versioned SQL migrations.
- Deployment: Render Blueprint.

## Run locally
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```
In another terminal:
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open http://localhost:5173. API docs: http://localhost:8000/docs.

## Core workflows
- Account registration and sign-in with hashed passwords and signed bearer tokens.
- Product catalogue, seller product management, cart checkout and order history.
- Ride request creation and driver trip status updates.
- Payment intent and transaction ledger records with provider integration boundaries.
- Role-aware seller, driver and administrator workspaces.

## Live-service requirements
The app never marks a payment as paid merely because a request was created. Live M-Pesa/card collection requires an approved payment provider, credentials, signed callback verification, reconciliation and operational testing. PataPlug does not hold customer funds in this initial release. Real ride dispatch requires driver onboarding, insurance, service coverage, maps/location integration and safety operations. Configure those partners before enabling live services.

## Configuration
See `backend/.env.example` and `frontend/.env.example`. Never commit secrets. Set a unique long `JWT_SECRET` and a production PostgreSQL `DATABASE_URL`.
