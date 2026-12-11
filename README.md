# PataPlug — Kenya-first global services platform

Full-stack MVP: React/Vite frontend, FastAPI backend, Supabase PostgreSQL database. Includes customer/provider registration, discovery, listing creation, orders, bookings, messaging and admin metrics.

## Deploy
Use the root `render.yaml` as a Render Blueprint. Create a Supabase project and run `supabase/migrations/0001_initial.sql` in its SQL Editor. Set the backend `DATABASE_URL` to Supabase's Session Pooler connection string, changing the scheme to `postgresql+psycopg://` and retaining `sslmode=require`. Set `JWT_SECRET` to a unique long random value and `CORS_ORIGINS` to the frontend Render URL. Set frontend `VITE_API_URL` to `https://YOUR-API.onrender.com/api`, then redeploy the static site.

## Local
Backend: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload` (set DATABASE_URL and JWT_SECRET first). Frontend: `cd frontend && npm install && npm run dev` (set VITE_API_URL=http://localhost:8000/api).

## Admin
Create a user, then promote the trusted account in Supabase SQL Editor: `update users set role='admin' where email='you@example.com';`

## Important boundaries
Payment status remains unpaid until a verified payment-provider webhook is implemented. Do not put database credentials or Supabase service-role keys in frontend variables. This is a deployable MVP foundation; configure email verification, password reset, rate limits, monitoring, backups, privacy/terms and payment-provider verification before public commercial launch.
