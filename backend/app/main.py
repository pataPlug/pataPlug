"""Python entry point for the existing Render Python 3 API service.

The frontend is a separate Vite application. This API intentionally starts in
DEMO_MODE until live payment and fulfilment integrations are configured.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

APP_VERSION = "2.0.0"
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "https://pataplug.onrender.com")
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() == "true"

app = FastAPI(
    title="PataPlug API",
    version=APP_VERSION,
    description="PataPlug platform API",
)

origins = [
    item.strip()
    for item in FRONTEND_ORIGIN.split(",")
    if item.strip()
]
origins.extend(["http://localhost:5173", "http://127.0.0.1:5173"])

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys(origins)),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "PataPlug API",
        "version": APP_VERSION,
        "mode": "demo" if DEMO_MODE else "live",
    }


@app.get("/api/v1/overview/health")
@app.get("/api/v1/health")
@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "PataPlug API",
        "version": APP_VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/overview")
def overview() -> dict[str, Any]:
    """Safe initial overview response; no fabricated transactions or balances."""
    return {
        "service": "PataPlug",
        "mode": "demo" if DEMO_MODE else "live",
        "currency": "KES",
        "modules": [
            {"id": "ppay", "name": "PPay", "status": "available"},
            {"id": "pmart", "name": "PMart", "status": "available"},
            {"id": "pmove", "name": "PMove", "status": "available"},
        ],
        "metrics": {
            "available_balance": 0,
            "transactions_today": 0,
            "pending_payments": 0,
        },
    }


@app.get("/api/v1/{module_name}/health")
def module_health(module_name: str) -> dict[str, Any]:
    allowed = {"ppay", "pmart", "pmove"}
    if module_name.lower() not in allowed:
        return {"status": "not_found", "module": module_name}
    return {
        "status": "ok",
        "module": module_name.lower(),
        "mode": "demo" if DEMO_MODE else "live",
    }
