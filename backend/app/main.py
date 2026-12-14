from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.auth_routes import router as auth_router
from app.api.service_routes import router as services_router
from app.api.domain_routes import router as domain_router
from app.api.provider_routes import router as provider_router
from app.db.migrations_runner import run_startup_migrations

app = FastAPI(
    title=settings.app_name,
    version="2.1.0",
    description="PataPlug modular services platform API",
)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
# Backward-compatible aliases for clients configured with the API root URL.
app.include_router(auth_router)
app.include_router(services_router, prefix=settings.api_v1_prefix)
app.include_router(domain_router, prefix=settings.api_v1_prefix)
app.include_router(provider_router, prefix=settings.api_v1_prefix)


@app.on_event("startup")
def apply_database_migrations():
    run_startup_migrations()


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "service": "PataPlug API", "version": "2.1.0"}

# Wrap the complete ASGI application so CORS headers are also present on
# unhandled 500 responses. This prevents browser clients from masking the
# underlying API error as a generic CORS/network failure.
app = CORSMiddleware(
    app,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Client-Info"],
)
