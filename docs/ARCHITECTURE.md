# PataPlug architecture
Each service owns a frontend module under frontend/src/services/<service>/ and a backend package under backend/app/modules/<service>/. Backend packages separate router, Pydantic schemas, persistence mapping and business/service logic. Shared configuration, database sessions and API assembly live outside service packages.

## Services
PDrive, PFood, PSend, PMart, PPay, PFix, PStay, PBook, PChat, PEvents, PHome, PWork, PLearn, PTravel, PHealth and Nenva.

## Local setup
Frontend: copy frontend/.env.example to frontend/.env, configure Supabase URL and anon key, run npm install && npm run dev in frontend/.
Backend: copy backend/.env.example to backend/.env, configure Supabase PostgreSQL DATABASE_URL, run pip install -r requirements.txt and uvicorn app.main:app --reload from backend/.
Apply supabase/migrations/*.sql using Supabase SQL Editor.

## Security and production work
Only the Supabase anon/publishable key belongs in browser code. Never expose service-role keys or database passwords. Before production transactions, add Supabase JWT verification, ownership and role authorization, rate limits, audit logs, payment provider callbacks and service-specific validation. The initial service-record endpoints are a modular foundation, not live payment/dispatch integrations.
