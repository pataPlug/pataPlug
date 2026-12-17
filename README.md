# PataPlug

Modular everyday-services and money platform. Two separately deployable apps live in this repository: `frontend/` (React + TypeScript + Vite) and `backend/` (Express + TypeScript + Prisma). Phase 1 includes PPay, PMart and PMove with one shared responsive app shell.

Backend shared plumbing lives in `src/core`; external providers in `src/integrations`; every vertical owns a self-contained folder in `src/modules`. Frontend app-wide logic lives in `src/core`, reusable components in `src/ui`, and screens in `src/features`.

Local: backend `cd backend && cp .env.example .env && npm install && npm run db:generate && npm run dev`; frontend `cd frontend && cp .env.example .env && npm install && npm run dev`.

Render: root `render.yaml` defines an API Web Service and a Static Site. Configure `FRONTEND_ORIGIN` and PostgreSQL `DATABASE_URL`; frontend receives `VITE_API_URL` from the backend host.

No login or registration is included. Sample balances, products, transactions and fares are demo-only. No live money transfers, checkout or ride dispatch. Daraja and Maps are integration placeholders only.
