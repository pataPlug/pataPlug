from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "PataPlug API"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    frontend_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

app = FastAPI(
    title=settings.app_name,
    version="3.0.0",
    description="PataPlug payments and mobility platform API.",
)

origins = [origin.strip() for origin in settings.frontend_origins.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "service": "PataPlug API", "version": "3.0.0"}


@app.get(f"{settings.api_v1_prefix}/platform", tags=["platform"])
def platform_info():
    return {
        "name": "PataPlug",
        "tagline": "One platform. Everyday possibilities.",
        "launch_country": "KE",
        "default_currency": "KES",
        "active_modules": ["pay_foundation", "move_foundation"],
        "planned_modules": ["food", "shopping", "send", "home_services", "stay"],
    }


@app.get(f"{settings.api_v1_prefix}/services", tags=["services"])
def list_services():
    return [
        {
            "id": "pay",
            "name": "PataPlug Pay",
            "description": "A foundation for payments, transaction records and payment-provider integrations.",
            "status": "foundation",
        },
        {
            "id": "move",
            "name": "PataPlug Move",
            "description": "A foundation for ride discovery and booking.",
            "status": "foundation",
        },
    ]
