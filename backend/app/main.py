from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import secrets
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("pataplug")

app = FastAPI(
    title="PataPlug API",
    version="1.1.0",
    description="Kenya-first modular services discovery platform",
)

origins = [item.strip() for item in os.getenv("CORS_ORIGINS", "*").split(",") if item.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

MODULES = [
    ("PDrive", "Transport", "Taxis, boda bodas, tuk-tuks, car hire and passenger transport."),
    ("PFood", "Food & restaurants", "Restaurants, menus and food options."),
    ("PSend", "Parcel delivery", "Couriers for parcels, documents and local deliveries."),
    ("PMart", "Shopping", "Shops, products and everyday essentials."),
    ("PPay", "Payments", "Supported payment services and payment information."),
    ("PFix", "Repairs & maintenance", "Plumbers, electricians, appliance repair and technicians."),
    ("PStay", "Accommodation", "Hotels, guest houses, apartments and places to stay."),
    ("PBook", "Appointments", "Appointment-based services and providers."),
    ("PChat", "Messages", "Customer and provider conversations."),
    ("PEvents", "Events & tickets", "Local events, venues and ticket information."),
    ("PHome", "Home services", "Cleaning, laundry, gardening and home assistance."),
    ("PWork", "Jobs & work", "Jobs, freelance opportunities and professional work."),
    ("PLearn", "Learning", "Tutors, courses, training and learning resources."),
    ("PTravel", "Travel", "Travel operators, destinations and trip services."),
    ("PHealth", "Healthcare", "Healthcare facilities and health services."),
    ("PFinance", "Personal finance", "Budgets, expenses and savings tools."),
    ("PInsure", "Insurance", "Insurance providers and policy information."),
    ("PTransfer", "Money transfers", "Money transfer and remittance services."),
    ("PBills", "Utility bills", "Common utility bill information and supported options."),
    ("PProperty", "Property", "Houses, land, rentals and commercial property."),
    ("PMove", "Moving & relocation", "Movers, packing, storage and relocation."),
    ("PFurnish", "Furniture & interiors", "Furniture, décor and interior design."),
    ("PEnergy", "Energy & solar", "Solar, electrical and backup power providers."),
    ("PSecure", "Security", "Security providers, alarms and CCTV services."),
    ("PAuto", "Vehicle services", "Mechanics, car wash, tyres and roadside help."),
    ("PCars", "Vehicles marketplace", "Cars, motorcycles, commercial vehicles and parts."),
    ("PDriveSchool", "Driving schools", "Driving schools, instructors and lessons."),
    ("PInspect", "Inspections", "Vehicle, property and equipment inspections."),
    ("PBeauty", "Beauty & grooming", "Salons, barbers, nail studios, makeup and spas."),
    ("PFitness", "Fitness & sports", "Gyms, trainers, sports facilities and fitness classes."),
    ("PFamily", "Child & family care", "Childcare, daycare and family support."),
    ("PCreative", "Creative services", "Photographers, videographers and designers."),
    ("PCare", "Personal care", "Laundry, dry cleaning, shoe cleaning and tailoring."),
    ("PPet", "Pet services", "Veterinary, grooming, boarding and pet care."),
    ("PLegal", "Legal services", "Legal professionals and consultation information."),
    ("PConsult", "Business professionals", "Accountants, tax advisers, auditors and consultants."),
    ("PPrint", "Printing & document services", "Printing, photocopying, scanning and typing."),
    ("PLogistics", "Logistics & warehousing", "Warehousing, fulfilment, bulk transport and distribution."),
    ("PBusiness", "Business support", "Administration and business support."),
    ("PMachinery", "Machinery & equipment hire", "Construction, farming, tool and generator rentals."),
    ("PWholesale", "Wholesale & suppliers", "Bulk suppliers, distributors and business supplies."),
    ("PBuild", "Construction", "Building materials, contractors, architects and engineers."),
    ("PCommunity", "Community & volunteering", "Volunteering, charity and community initiatives."),
    ("PPublic", "Public services directory", "Public service information and official sources."),
    ("PRecycle", "Waste & recycling", "Waste collection, recycling and scrap collection."),
    ("PFind", "Lost & found", "Lost and found items in local communities."),
    ("PCinema", "Cinema", "Cinemas, film schedules and ticket information."),
    ("PMedia", "Local media", "Local creators, podcasts, publications and media."),
    ("PSports", "Sports facilities", "Pitches, courts, coaches and recreation facilities."),
    ("PExplore", "Places & experiences", "Attractions, cultural experiences and guided activities."),
    ("PAgro", "Agriculture", "Farmers, produce, agricultural equipment and advice."),
]

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    email: str = Field(min_length=5, max_length=254)
    phone: str = Field(min_length=9, max_length=20)
    password: str = Field(min_length=10, max_length=128)

class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)

class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    database: str

def database_url() -> str | None:
    value = os.getenv("DATABASE_URL", "").strip()
    if not value:
        return None
    if value.startswith("postgres://"):
        value = "postgresql://" + value[len("postgres://"):]
    if value.startswith("postgresql://"):
        value = value.replace("postgresql://", "postgresql+psycopg://", 1)
    return value

def initialize_database(engine: Engine) -> None:
    statements = [
        "CREATE EXTENSION IF NOT EXISTS pgcrypto",
        """CREATE TABLE IF NOT EXISTS service_categories (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            code VARCHAR(40) NOT NULL UNIQUE,
            name VARCHAR(120) NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )""",
        """CREATE TABLE IF NOT EXISTS public_business_listings (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            display_name VARCHAR(180) NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            category_code VARCHAR(40) NOT NULL REFERENCES service_categories(code),
            county VARCHAR(100),
            town VARCHAR(120),
            address TEXT,
            latitude DOUBLE PRECISION,
            longitude DOUBLE PRECISION,
            contact_phone VARCHAR(40),
            public_status VARCHAR(24) NOT NULL DEFAULT 'pending',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )""",
        "CREATE INDEX IF NOT EXISTS idx_public_business_category ON public_business_listings(category_code)",
        "CREATE INDEX IF NOT EXISTS idx_public_business_area ON public_business_listings(county, town)",
        """CREATE TABLE IF NOT EXISTS service_provider_profiles (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            display_name VARCHAR(180) NOT NULL,
            service_codes TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
            latitude DOUBLE PRECISION NOT NULL,
            longitude DOUBLE PRECISION NOT NULL,
            is_available BOOLEAN NOT NULL DEFAULT FALSE,
            vehicle_type VARCHAR(80),
            vehicle_registration VARCHAR(40),
            rating DOUBLE PRECISION,
            completed_jobs INTEGER NOT NULL DEFAULT 0,
            public_status VARCHAR(24) NOT NULL DEFAULT 'pending',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )""",
        "CREATE INDEX IF NOT EXISTS idx_provider_service_available ON service_provider_profiles USING GIN(service_codes)",
        "CREATE INDEX IF NOT EXISTS idx_provider_location ON service_provider_profiles(latitude, longitude)",
    ]
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))
        for code, name, description in MODULES:
            connection.execute(
                text("""INSERT INTO service_categories (code, name, description)
                        VALUES (:code, :name, :description)
                        ON CONFLICT (code) DO UPDATE
                        SET name = EXCLUDED.name, description = EXCLUDED.description"""),
                {"code": code, "name": name, "description": description},
            )
        migrations_dir = Path(__file__).resolve().parents[2] / "database" / "migrations"
        for migration_name in ("002_platform_core.sql", "003_account_auth.sql"):
            migration_path = migrations_dir / migration_name
            if not migration_path.is_file():
                raise RuntimeError(f"Required platform migration is missing: {migration_path}")
            migration_sql = migration_path.read_text(encoding="utf-8")
            for statement in migration_sql.split(";"):
                if statement.strip():
                    connection.execute(text(statement))

@app.on_event("startup")
def startup() -> None:
    url = database_url()
    app.state.engine = None
    app.state.database_error = None
    if not url:
        logger.warning("DATABASE_URL is not configured; API is running in catalogue-only mode")
        return
    try:
        engine = create_engine(url, pool_pre_ping=True, pool_recycle=300)
        initialize_database(engine)
        app.state.engine = engine
        logger.info("PostgreSQL connected and PataPlug catalogue initialized")
    except Exception as exc:
        app.state.database_error = str(exc)
        logger.exception("PostgreSQL initialization failed; API remains available for catalogue reads")

@app.on_event("shutdown")
def shutdown() -> None:
    engine = getattr(app.state, "engine", None)
    if engine is not None:
        engine.dispose()

def _account_engine() -> Engine:
    engine = getattr(app.state, "engine", None)
    if engine is None:
        raise HTTPException(status_code=503, detail="Account services require the platform database.")
    return engine

def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1)
    return base64.urlsafe_b64encode(salt).decode() + chr(36) + base64.urlsafe_b64encode(digest).decode()

def _verify_password(password: str, stored: str) -> bool:
    try:
        salt_text, digest_text = stored.split(chr(36), 1)
        salt = base64.urlsafe_b64decode(salt_text.encode())
        expected = base64.urlsafe_b64decode(digest_text.encode())
        actual = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False

def _make_token(subject: str, role: str) -> str:
    secret = os.getenv("AUTH_SECRET_KEY", "")
    if len(secret) < 32:
        raise HTTPException(status_code=503, detail="AUTH_SECRET_KEY (32+ characters) is not configured.")
    payload = base64.urlsafe_b64encode(json.dumps({"sub": subject, "role": role, "exp": int(time.time()) + 86400}).encode()).decode().rstrip("=")
    signature = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
    return payload + "." + base64.urlsafe_b64encode(signature).decode().rstrip("=")

def _claims(authorization: str | None) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    try:
        payload, signature = authorization[7:].split(".", 1)
        secret = os.getenv("AUTH_SECRET_KEY", "")
        expected = base64.urlsafe_b64encode(hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()).decode().rstrip("=")
        if not secret or not hmac.compare_digest(signature, expected):
            raise ValueError("signature")
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if claims.get("exp", 0) < time.time():
            raise ValueError("expired")
        return claims
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Session invalid or expired.") from exc

@app.post("/api/auth/register")
def register_account(data: RegisterRequest) -> dict[str, Any]:
    email, phone = data.email.strip().lower(), data.phone.strip()
    if "@" not in email:
        raise HTTPException(status_code=422, detail="Enter a valid email address.")
    with _account_engine().begin() as db:
        existing = db.execute(text("SELECT 1 FROM platform_users WHERE LOWER(email)=:email OR phone_e164=:phone"), {"email": email, "phone": phone}).first()
        if existing:
            raise HTTPException(status_code=409, detail="Email or phone is already registered.")
        row = db.execute(text("INSERT INTO platform_users(phone_e164,display_name,email,password_hash) VALUES(:phone,:name,:email,:password_hash) RETURNING id::text AS id,display_name,email"), {"phone": phone, "name": data.name.strip(), "email": email, "password_hash": _hash_password(data.password)}).mappings().one()
        db.execute(text("INSERT INTO user_roles(user_id,role) VALUES(:id, 'customer')"), {"id": row["id"]})
    return {"token": _make_token(row["id"], "customer"), "user": dict(row), "role": "customer"}

@app.post("/api/auth/login")
def login_account(data: LoginRequest) -> dict[str, Any]:
    with _account_engine().connect() as db:
        row = db.execute(text("SELECT id::text AS id,display_name,email,password_hash,account_status FROM platform_users WHERE LOWER(email)=:email"), {"email": data.email.strip().lower()}).mappings().first()
    if not row or row["account_status"] != "active" or not row["password_hash"] or not _verify_password(data.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    return {"token": _make_token(row["id"], "customer"), "user": {"id": row["id"], "display_name": row["display_name"], "email": row["email"]}, "role": "customer"}

@app.post("/api/admin/login")
def admin_login(data: LoginRequest) -> dict[str, Any]:
    email = os.getenv("ADMIN_EMAIL", "pataplug@gmail.com").strip().lower()
    password = os.getenv("ADMIN_PASSWORD", "")
    if not password:
        raise HTTPException(status_code=503, detail="ADMIN_PASSWORD is not configured on the API.")
    if not hmac.compare_digest(data.email.strip().lower(), email) or not hmac.compare_digest(data.password, password):
        raise HTTPException(status_code=401, detail="Admin email or password is incorrect.")
    return {"token": _make_token(email, "admin"), "user": {"email": email}, "role": "admin"}

@app.get("/api/auth/me")
def auth_me(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    claims = _claims(authorization)
    if claims.get("role") == "admin":
        if claims.get("sub") != os.getenv("ADMIN_EMAIL", "pataplug@gmail.com").strip().lower():
            raise HTTPException(status_code=403, detail="Admin access denied.")
        return {"role": "admin", "email": claims["sub"]}
    with _account_engine().connect() as db:
        row = db.execute(text("SELECT id::text AS id,display_name,email,account_status FROM platform_users WHERE id=:id"), {"id": claims["sub"]}).mappings().first()
    if not row or row["account_status"] != "active":
        raise HTTPException(status_code=401, detail="Account unavailable.")
    return {"role": claims.get("role", "customer"), "user": dict(row)}

@app.get("/api/admin/overview")
def admin_overview(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    claims = _claims(authorization)
    if claims.get("role") != "admin" or claims.get("sub") != os.getenv("ADMIN_EMAIL", "pataplug@gmail.com").strip().lower():
        raise HTTPException(status_code=403, detail="Admin access required.")
    with _account_engine().connect() as db:
        users = db.execute(text("SELECT COUNT(*) FROM platform_users")).scalar_one()
        providers = db.execute(text("SELECT COUNT(*) FROM provider_profiles")).scalar_one()
        requests = db.execute(text("SELECT COUNT(*) FROM service_requests")).scalar_one()
        pending = db.execute(text("SELECT COUNT(*) FROM provider_profiles WHERE verification_status='pending'")).scalar_one()
    return {"users": users, "providers": providers, "requests": requests, "pending_provider_reviews": pending}

@app.get("/")
def root() -> dict[str, str]:
    return {"name": "PataPlug API", "status": "running", "docs": "/docs"}
@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    engine = getattr(app.state, "engine", None)
    if engine is None:
        db_state = "not_configured" if not os.getenv("DATABASE_URL") else "unavailable"
    else:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            db_state = "connected"
        except Exception:
            db_state = "unavailable"
    return HealthResponse(
        status="ok" if db_state in ("connected", "not_configured") else "degraded",
        service="PataPlug API",
        version="1.1.0",
        database=db_state,
    )

@app.get("/api/services")
def list_services() -> dict[str, Any]:
    engine = getattr(app.state, "engine", None)
    if engine is not None:
        try:
            with engine.connect() as connection:
                rows = connection.execute(
                    text("SELECT code, name, description FROM service_categories WHERE is_enabled = TRUE ORDER BY name")
                ).mappings().all()
            return {"count": len(rows), "items": [dict(row) | {"availability": "directory_ready"} for row in rows]}
        except Exception:
            logger.exception("Could not read service catalogue from PostgreSQL; using built-in catalogue")
    return {
        "count": len(MODULES),
        "items": [{"code": code, "name": name, "description": description, "availability": "directory_ready"} for code, name, description in MODULES],
    }

@app.get("/api/services/{code}")
def get_service(code: str) -> dict[str, str]:
    for module_code, name, description in MODULES:
        if module_code.lower() == code.lower():
            return {"code": module_code, "name": name, "description": description, "availability": "directory_ready"}
    raise HTTPException(status_code=404, detail="Service category not found")

@app.get("/api/businesses")
def list_businesses(
    q: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=40),
    county: str | None = Query(default=None, max_length=100),
    town: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    engine = getattr(app.state, "engine", None)
    if engine is None:
        if getattr(app.state, "database_error", None):
            raise HTTPException(status_code=503, detail="Business directory is temporarily unavailable")
        return {"count": 0, "items": [], "message": "Business listings are not connected yet."}
    filters = ["public_status = 'published'"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    for key, value in (("category_code", category), ("county", county), ("town", town)):
        if value:
            filters.append(f"LOWER({key}) = LOWER(:{key})")
            params[key] = value.strip()
    if q and q.strip():
        filters.append("(display_name ILIKE :q OR description ILIKE :q OR COALESCE(address, '') ILIKE :q)")
        params["q"] = f"%{q.strip()}%"
    where = " AND ".join(filters)
    try:
        with engine.connect() as connection:
            total = connection.execute(text(f"SELECT COUNT(*) FROM public_business_listings WHERE {where}"), params).scalar_one()
            rows = connection.execute(
                text(f"""SELECT id::text AS id, display_name, description, category_code,
                                county, town, address, latitude, longitude, contact_phone
                         FROM public_business_listings WHERE {where}
                         ORDER BY display_name LIMIT :limit OFFSET :offset"""),
                params,
            ).mappings().all()
        return {"count": total, "items": [dict(row) for row in rows]}
    except Exception as exc:
        logger.exception("Business directory query failed")
        raise HTTPException(status_code=503, detail="Business directory is temporarily unavailable") from exc


@app.get("/api/providers/nearby")
def nearby_providers(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    service_code: str = Query(default="PDrive", max_length=40),
    radius_km: float = Query(default=25, gt=0, le=100),
    limit: int = Query(default=20, ge=1, le=50),
) -> dict[str, Any]:
    """Return approved, opted-in providers near a pickup point without exposing home addresses."""
    engine = getattr(app.state, "engine", None)
    if engine is None:
        return {"count": 0, "items": [], "message": "Provider matching is unavailable until the database is connected."}
    distance = """(6371 * acos(LEAST(1, GREATEST(-1,
        cos(radians(:latitude)) * cos(radians(latitude)) *
        cos(radians(longitude) - radians(:longitude)) +
        sin(radians(:latitude)) * sin(radians(latitude))
    ))))"""
    try:
        with engine.connect() as connection:
            rows = connection.execute(text(f"""SELECT id::text AS id, display_name, vehicle_type,
                vehicle_registration, rating, completed_jobs,
                ROUND(({distance})::numeric, 1)::float AS distance_km,
                GREATEST(1, CEIL(({distance}) / 22.0 * 60))::int AS eta_minutes
                FROM service_provider_profiles
                WHERE public_status = 'approved' AND is_available = TRUE
                  AND :service_code = ANY(service_codes)
                  AND ({distance}) <= :radius_km
                ORDER BY ({distance}) ASC LIMIT :limit"""), {
                "latitude": latitude, "longitude": longitude, "service_code": service_code,
                "radius_km": radius_km, "limit": limit,
            }).mappings().all()
        return {"count": len(rows), "items": [dict(row) for row in rows],
                "eta_note": "Arrival times are distance-based estimates, not live traffic navigation."}
    except Exception as exc:
        logger.exception("Nearby provider matching failed")
        raise HTTPException(status_code=503, detail="Nearby provider matching is temporarily unavailable") from exc
 + base64.urlsafe_b64encode(digest).decode()
def _verify_password(password: str, stored: str) -> bool:
    try:
        salt_text, digest_text = stored.split(' -> dict[str, str]:
    return {"name": "PataPlug API", "status": "running", "docs": "/docs"}

@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    engine = getattr(app.state, "engine", None)
    if engine is None:
        db_state = "not_configured" if not os.getenv("DATABASE_URL") else "unavailable"
    else:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            db_state = "connected"
        except Exception:
            db_state = "unavailable"
    return HealthResponse(
        status="ok" if db_state in ("connected", "not_configured") else "degraded",
        service="PataPlug API",
        version="1.1.0",
        database=db_state,
    )

@app.get("/api/services")
def list_services() -> dict[str, Any]:
    engine = getattr(app.state, "engine", None)
    if engine is not None:
        try:
            with engine.connect() as connection:
                rows = connection.execute(
                    text("SELECT code, name, description FROM service_categories WHERE is_enabled = TRUE ORDER BY name")
                ).mappings().all()
            return {"count": len(rows), "items": [dict(row) | {"availability": "directory_ready"} for row in rows]}
        except Exception:
            logger.exception("Could not read service catalogue from PostgreSQL; using built-in catalogue")
    return {
        "count": len(MODULES),
        "items": [{"code": code, "name": name, "description": description, "availability": "directory_ready"} for code, name, description in MODULES],
    }

@app.get("/api/services/{code}")
def get_service(code: str) -> dict[str, str]:
    for module_code, name, description in MODULES:
        if module_code.lower() == code.lower():
            return {"code": module_code, "name": name, "description": description, "availability": "directory_ready"}
    raise HTTPException(status_code=404, detail="Service category not found")

@app.get("/api/businesses")
def list_businesses(
    q: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=40),
    county: str | None = Query(default=None, max_length=100),
    town: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    engine = getattr(app.state, "engine", None)
    if engine is None:
        if getattr(app.state, "database_error", None):
            raise HTTPException(status_code=503, detail="Business directory is temporarily unavailable")
        return {"count": 0, "items": [], "message": "Business listings are not connected yet."}
    filters = ["public_status = 'published'"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    for key, value in (("category_code", category), ("county", county), ("town", town)):
        if value:
            filters.append(f"LOWER({key}) = LOWER(:{key})")
            params[key] = value.strip()
    if q and q.strip():
        filters.append("(display_name ILIKE :q OR description ILIKE :q OR COALESCE(address, '') ILIKE :q)")
        params["q"] = f"%{q.strip()}%"
    where = " AND ".join(filters)
    try:
        with engine.connect() as connection:
            total = connection.execute(text(f"SELECT COUNT(*) FROM public_business_listings WHERE {where}"), params).scalar_one()
            rows = connection.execute(
                text(f"""SELECT id::text AS id, display_name, description, category_code,
                                county, town, address, latitude, longitude, contact_phone
                         FROM public_business_listings WHERE {where}
                         ORDER BY display_name LIMIT :limit OFFSET :offset"""),
                params,
            ).mappings().all()
        return {"count": total, "items": [dict(row) for row in rows]}
    except Exception as exc:
        logger.exception("Business directory query failed")
        raise HTTPException(status_code=503, detail="Business directory is temporarily unavailable") from exc


@app.get("/api/providers/nearby")
def nearby_providers(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    service_code: str = Query(default="PDrive", max_length=40),
    radius_km: float = Query(default=25, gt=0, le=100),
    limit: int = Query(default=20, ge=1, le=50),
) -> dict[str, Any]:
    """Return approved, opted-in providers near a pickup point without exposing home addresses."""
    engine = getattr(app.state, "engine", None)
    if engine is None:
        return {"count": 0, "items": [], "message": "Provider matching is unavailable until the database is connected."}
    distance = """(6371 * acos(LEAST(1, GREATEST(-1,
        cos(radians(:latitude)) * cos(radians(latitude)) *
        cos(radians(longitude) - radians(:longitude)) +
        sin(radians(:latitude)) * sin(radians(latitude))
    ))))"""
    try:
        with engine.connect() as connection:
            rows = connection.execute(text(f"""SELECT id::text AS id, display_name, vehicle_type,
                vehicle_registration, rating, completed_jobs,
                ROUND(({distance})::numeric, 1)::float AS distance_km,
                GREATEST(1, CEIL(({distance}) / 22.0 * 60))::int AS eta_minutes
                FROM service_provider_profiles
                WHERE public_status = 'approved' AND is_available = TRUE
                  AND :service_code = ANY(service_codes)
                  AND ({distance}) <= :radius_km
                ORDER BY ({distance}) ASC LIMIT :limit"""), {
                "latitude": latitude, "longitude": longitude, "service_code": service_code,
                "radius_km": radius_km, "limit": limit,
            }).mappings().all()
        return {"count": len(rows), "items": [dict(row) for row in rows],
                "eta_note": "Arrival times are distance-based estimates, not live traffic navigation."}
    except Exception as exc:
        logger.exception("Nearby provider matching failed")
        raise HTTPException(status_code=503, detail="Nearby provider matching is temporarily unavailable") from exc
, 1); salt = base64.urlsafe_b64decode(salt_text); expected = base64.urlsafe_b64decode(digest_text)
        return hmac.compare_digest(hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1), expected)
    except Exception: return False
def _make_token(subject: str, role: str) -> str:
    secret = os.getenv('AUTH_SECRET_KEY', '')
    if len(secret) < 32: raise HTTPException(status_code=503, detail='AUTH_SECRET_KEY (32+ characters) is not configured.')
    payload = base64.urlsafe_b64encode(json.dumps({'sub':subject,'role':role,'exp':int(time.time())+86400}).encode()).decode().rstrip('=')
    sig = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
    return payload + '.' + base64.urlsafe_b64encode(sig).decode().rstrip('=')
def _claims(authorization: str | None) -> dict[str, Any]:
    if not authorization or not authorization.startswith('Bearer '): raise HTTPException(status_code=401, detail='Sign in to continue.')
    try:
        payload, signature = authorization[7:].split('.',1); secret = os.getenv('AUTH_SECRET_KEY','')
        expected = base64.urlsafe_b64encode(hmac.new(secret.encode(),payload.encode(),hashlib.sha256).digest()).decode().rstrip('=')
        if not secret or not hmac.compare_digest(signature,expected): raise ValueError('signature')
        claims = json.loads(base64.urlsafe_b64decode(payload + '=' * (-len(payload)%4)))
        if claims.get('exp',0) < time.time(): raise ValueError('expired')
        return claims
    except Exception as exc: raise HTTPException(status_code=401, detail='Session invalid or expired.') from exc
@app.post('/api/auth/register')
def register_account(data: RegisterRequest) -> dict[str, Any]:
    email, phone = data.email.strip().lower(), data.phone.strip()
    if '@' not in email: raise HTTPException(status_code=422, detail='Enter a valid email address.')
    with _account_engine().begin() as db:
        if db.execute(text('SELECT 1 FROM platform_users WHERE LOWER(email)=:e OR phone_e164=:p'),{'e':email,'p':phone}).first(): raise HTTPException(status_code=409, detail='Email or phone is already registered.')
        row=db.execute(text('INSERT INTO platform_users(phone_e164,display_name,email,password_hash) VALUES(:p,:n,:e,:h) RETURNING id::text AS id,display_name,email'),{'p':phone,'n':data.name.strip(),'e':email,'h':_hash_password(data.password)}).mappings().one()
        db.execute(text("INSERT INTO user_roles(user_id,role) VALUES(:id,'customer')"),{'id':row['id']})
    return {'token':_make_token(row['id'],'customer'),'user':dict(row),'role':'customer'}
@app.post('/api/auth/login')
def login_account(data: LoginRequest) -> dict[str, Any]:
    with _account_engine().connect() as db: row=db.execute(text('SELECT id::text AS id,display_name,email,password_hash,account_status FROM platform_users WHERE LOWER(email)=:e'),{'e':data.email.strip().lower()}).mappings().first()
    if not row or row['account_status']!='active' or not row['password_hash'] or not _verify_password(data.password,row['password_hash']): raise HTTPException(status_code=401,detail='Email or password is incorrect.')
    return {'token':_make_token(row['id'],'customer'),'user':{'id':row['id'],'display_name':row['display_name'],'email':row['email']},'role':'customer'}
@app.post('/api/admin/login')
def admin_login(data: LoginRequest) -> dict[str, Any]:
    email=os.getenv('ADMIN_EMAIL','pataplug@gmail.com').strip().lower(); password=os.getenv('ADMIN_PASSWORD','')
    if not password: raise HTTPException(status_code=503,detail='ADMIN_PASSWORD is not configured on the API.')
    if not hmac.compare_digest(data.email.strip().lower(),email) or not hmac.compare_digest(data.password,password): raise HTTPException(status_code=401,detail='Admin email or password is incorrect.')
    return {'token':_make_token(email,'admin'),'user':{'email':email},'role':'admin'}
@app.get('/api/auth/me')
def auth_me(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    claims=_claims(authorization)
    if claims.get('role')=='admin':
        if claims.get('sub')!=os.getenv('ADMIN_EMAIL','pataplug@gmail.com').strip().lower(): raise HTTPException(status_code=403,detail='Admin access denied.')
        return {'role':'admin','email':claims['sub']}
    with _account_engine().connect() as db: row=db.execute(text('SELECT id::text AS id,display_name,email,account_status FROM platform_users WHERE id=:id'),{'id':claims['sub']}).mappings().first()
    if not row or row['account_status']!='active': raise HTTPException(status_code=401,detail='Account unavailable.')
    return {'role':claims.get('role','customer'),'user':dict(row)}
@app.get('/api/admin/overview')
def admin_overview(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    claims=_claims(authorization)
    if claims.get('role')!='admin' or claims.get('sub')!=os.getenv('ADMIN_EMAIL','pataplug@gmail.com').strip().lower(): raise HTTPException(status_code=403,detail='Admin access required.')
    with _account_engine().connect() as db:
        users=db.execute(text('SELECT COUNT(*) FROM platform_users')).scalar_one()
        providers=db.execute(text('SELECT COUNT(*) FROM provider_profiles')).scalar_one()
        requests=db.execute(text('SELECT COUNT(*) FROM service_requests')).scalar_one()
        pending=db.execute(text("SELECT COUNT(*) FROM provider_profiles WHERE verification_status='pending'")).scalar_one()
    return {'users':users,'providers':providers,'requests':requests,'pending_provider_reviews':pending}
@app.get("/")
def root() -> dict[str, str]:
    return {"name": "PataPlug API", "status": "running", "docs": "/docs"}

@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    engine = getattr(app.state, "engine", None)
    if engine is None:
        db_state = "not_configured" if not os.getenv("DATABASE_URL") else "unavailable"
    else:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            db_state = "connected"
        except Exception:
            db_state = "unavailable"
    return HealthResponse(
        status="ok" if db_state in ("connected", "not_configured") else "degraded",
        service="PataPlug API",
        version="1.1.0",
        database=db_state,
    )

@app.get("/api/services")
def list_services() -> dict[str, Any]:
    engine = getattr(app.state, "engine", None)
    if engine is not None:
        try:
            with engine.connect() as connection:
                rows = connection.execute(
                    text("SELECT code, name, description FROM service_categories WHERE is_enabled = TRUE ORDER BY name")
                ).mappings().all()
            return {"count": len(rows), "items": [dict(row) | {"availability": "directory_ready"} for row in rows]}
        except Exception:
            logger.exception("Could not read service catalogue from PostgreSQL; using built-in catalogue")
    return {
        "count": len(MODULES),
        "items": [{"code": code, "name": name, "description": description, "availability": "directory_ready"} for code, name, description in MODULES],
    }

@app.get("/api/services/{code}")
def get_service(code: str) -> dict[str, str]:
    for module_code, name, description in MODULES:
        if module_code.lower() == code.lower():
            return {"code": module_code, "name": name, "description": description, "availability": "directory_ready"}
    raise HTTPException(status_code=404, detail="Service category not found")

@app.get("/api/businesses")
def list_businesses(
    q: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, max_length=40),
    county: str | None = Query(default=None, max_length=100),
    town: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    engine = getattr(app.state, "engine", None)
    if engine is None:
        if getattr(app.state, "database_error", None):
            raise HTTPException(status_code=503, detail="Business directory is temporarily unavailable")
        return {"count": 0, "items": [], "message": "Business listings are not connected yet."}
    filters = ["public_status = 'published'"]
    params: dict[str, Any] = {"limit": limit, "offset": offset}
    for key, value in (("category_code", category), ("county", county), ("town", town)):
        if value:
            filters.append(f"LOWER({key}) = LOWER(:{key})")
            params[key] = value.strip()
    if q and q.strip():
        filters.append("(display_name ILIKE :q OR description ILIKE :q OR COALESCE(address, '') ILIKE :q)")
        params["q"] = f"%{q.strip()}%"
    where = " AND ".join(filters)
    try:
        with engine.connect() as connection:
            total = connection.execute(text(f"SELECT COUNT(*) FROM public_business_listings WHERE {where}"), params).scalar_one()
            rows = connection.execute(
                text(f"""SELECT id::text AS id, display_name, description, category_code,
                                county, town, address, latitude, longitude, contact_phone
                         FROM public_business_listings WHERE {where}
                         ORDER BY display_name LIMIT :limit OFFSET :offset"""),
                params,
            ).mappings().all()
        return {"count": total, "items": [dict(row) for row in rows]}
    except Exception as exc:
        logger.exception("Business directory query failed")
        raise HTTPException(status_code=503, detail="Business directory is temporarily unavailable") from exc


@app.get("/api/providers/nearby")
def nearby_providers(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    service_code: str = Query(default="PDrive", max_length=40),
    radius_km: float = Query(default=25, gt=0, le=100),
    limit: int = Query(default=20, ge=1, le=50),
) -> dict[str, Any]:
    """Return approved, opted-in providers near a pickup point without exposing home addresses."""
    engine = getattr(app.state, "engine", None)
    if engine is None:
        return {"count": 0, "items": [], "message": "Provider matching is unavailable until the database is connected."}
    distance = """(6371 * acos(LEAST(1, GREATEST(-1,
        cos(radians(:latitude)) * cos(radians(latitude)) *
        cos(radians(longitude) - radians(:longitude)) +
        sin(radians(:latitude)) * sin(radians(latitude))
    ))))"""
    try:
        with engine.connect() as connection:
            rows = connection.execute(text(f"""SELECT id::text AS id, display_name, vehicle_type,
                vehicle_registration, rating, completed_jobs,
                ROUND(({distance})::numeric, 1)::float AS distance_km,
                GREATEST(1, CEIL(({distance}) / 22.0 * 60))::int AS eta_minutes
                FROM service_provider_profiles
                WHERE public_status = 'approved' AND is_available = TRUE
                  AND :service_code = ANY(service_codes)
                  AND ({distance}) <= :radius_km
                ORDER BY ({distance}) ASC LIMIT :limit"""), {
                "latitude": latitude, "longitude": longitude, "service_code": service_code,
                "radius_km": radius_km, "limit": limit,
            }).mappings().all()
        return {"count": len(rows), "items": [dict(row) for row in rows],
                "eta_note": "Arrival times are distance-based estimates, not live traffic navigation."}
    except Exception as exc:
        logger.exception("Nearby provider matching failed")
        raise HTTPException(status_code=503, detail="Nearby provider matching is temporarily unavailable") from exc
