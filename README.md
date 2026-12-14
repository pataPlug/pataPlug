# PataPlug

Kenya-first, modular services discovery platform.

## Structure
- `frontend/`: React + Vite responsive web app.
- `backend/`: FastAPI API and service catalogue.
- `database/`: PostgreSQL schema and migrations.

## Local development
Frontend:
```bash
cd frontend
npm install
npm run dev
```

Backend:
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Set `DATABASE_URL` to a Render PostgreSQL connection string when database-backed features are enabled. The public discovery experience does not require accounts.

## Current scope
The initial build provides public discovery, service categories, search, location selection, service detail routes, and API foundations. Booking, payments, messaging, provider operations and regulated integrations must be connected and tested before being represented as live.
