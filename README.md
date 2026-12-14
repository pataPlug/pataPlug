# PataPlug

PataPlug is a Kenya-first super-app foundation bringing everyday services into one platform, with Nenva AI as its built-in assistant.

## Architecture
- `src/`: React + Vite customer web application.
- `backend/`: FastAPI REST API.
- PostgreSQL: persistent application database.
- `render.yaml`: Render Blueprint for the static frontend, API and PostgreSQL database.

## Local development
### Frontend
```bash
npm install
npm run dev
```
Set `VITE_API_URL=http://localhost:8000` in `.env.local`.

### Backend
```bash
cd backend
python -m venv .venv
# Activate the virtual environment, then:
pip install -r requirements.txt
uvicorn app:app --reload
```
Copy `.env.example` to `.env` and configure the values.

## Render
The Blueprint defines three connected resources. Review the Blueprint in Render before applying it to an existing workspace, to avoid creating duplicate resources. Set Daraja and OpenRouter credentials in the Render dashboard; never commit secrets.

## Current scope
The foundation includes service discovery, customer registration/login, authenticated service requests and the Nenva chat endpoint. Payment collection, provider onboarding, dispatch, messaging and other service-specific workflows must be integrated and tested with their real providers before being represented as live.
