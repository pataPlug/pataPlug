# PataPlug

A modular multi-service platform. Each service has its own frontend module and FastAPI backend package; Supabase PostgreSQL stores platform data.

## Layout
- frontend/: React + Vite customer application
- backend/: FastAPI API, shared infrastructure and isolated service modules
- supabase/migrations/: versioned PostgreSQL migrations
- docs/: architecture and extension guide

Services: PDrive, PFood, PSend, PMart, PPay, PFix, PStay, PBook, PChat, PEvents, PHome, PWork, PLearn, PTravel, PHealth and Nenva.

See docs/ARCHITECTURE.md for setup and security notes. Never commit secrets.
