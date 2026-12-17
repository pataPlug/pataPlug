# PataPlug

PataPlug is split into two independently deployable applications in this repository. This release is a responsive demo with sample data and no login or registration.

## Structure
- `frontend/` — React + Vite customer application (Render Static Site).
- `backend/` — Express API and demo data (Render Web Service).

## Frontend deployment (Render Static Site)
- Root Directory: `frontend`
- Build Command: `npm install && npm run build`
- Publish Directory: `dist`
- Environment: `VITE_API_URL=https://YOUR-BACKEND.onrender.com`

Local run: `cd frontend && npm install && npm run dev`

## Backend deployment (Render Web Service)
- Root Directory: `backend`
- Build Command: `npm install`
- Start Command: `npm start`
- Environment: `FRONTEND_ORIGIN=https://YOUR-FRONTEND.onrender.com`

Local run: `cd backend && npm install && npm run dev`

API endpoints: `GET /health` and `GET /api/v1/demo/overview`.

## Demo limitations
PPay balances and transactions, PMart products and basket actions, and PMove ride estimates are demonstration data. No real funds are transferred, orders placed, or drivers dispatched. Authentication and registration are intentionally excluded. Production payments, commerce, transport, identity and persistent storage are not yet connected.
