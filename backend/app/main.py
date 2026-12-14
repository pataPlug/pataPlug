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
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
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

class ProviderProfileRequest(BaseModel):
    public_name: str = Field(min_length=2, max_length=160)
    bio: str = Field(default="", max_length=2000)

class ProviderOfferingRequest(BaseModel):
    service_code: str = Field(min_length=2, max_length=40)
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=2000)
    base_price_minor: int | None = Field(default=None, ge=0)

class ProviderLocationRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

class ProviderAvailabilityRequest(BaseModel):
    availability_status: str

class ServiceRequestCreate(BaseModel):
    service_code: str = Field(min_length=2, max_length=40)
    request_data: dict[str, Any] = Field(default_factory=dict)
    pickup_label: str | None = Field(default=None, max_length=500)
    pickup_latitude: float | None = Field(default=None, ge=-90, le=90)
    pickup_longitude: float | None = Field(default=None, ge=-180, le=180)
    destination_label: str | None = Field(default=None, max_length=500)
    destination_latitude: float | None = Field(default=None, ge=-90, le=90)
    destination_longitude: float | None = Field(default=None, ge=-180, le=180)
    idempotency_key: str = Field(min_length=8, max_length=100)
    selected_provider_user_id: str | None = None

class RequestStatusUpdate(BaseModel):
    status: str
    note: str = Field(default="", max_length=1000)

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
            # The migration runner executes statements individually, so remove
            # full-line SQL comments before splitting on semicolons. Otherwise
            # a comment immediately before CREATE TABLE is sent to PostgreSQL
            # as part of the SQL statement and causes initialization to fail.
            migration_sql = "\n".join(
                line for line in migration_sql.splitlines()
                if not line.lstrip().startswith("--")
            )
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
    return f"{base64.urlsafe_b64encode(salt).decode()}:{base64.urlsafe_b64encode(digest).decode()}"

def _verify_password(password: str, stored: str) -> bool:
    try:
        salt_text, digest_text = stored.split(":", 1)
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
    encoded = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    return f"{payload}.{encoded}"

def _claims(authorization: str | None) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    try:
        payload, signature = authorization[7:].split(".", 1)
        secret = os.getenv("AUTH_SECRET_KEY", "")
        raw = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
        expected = base64.urlsafe_b64encode(raw).decode().rstrip("=")
        if not secret or not hmac.compare_digest(signature, expected):
            raise ValueError("signature")
        padded = payload + ("=" * (-len(payload) % 4))
        claims = json.loads(base64.urlsafe_b64decode(padded))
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
    user = {"id": row["id"], "display_name": row["display_name"], "email": row["email"]}
    return {"token": _make_token(row["id"], "customer"), "user": user, "role": "customer"}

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


@app.get("/api/admin/providers/pending")
def admin_pending_providers(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    claims = _claims(authorization)
    if claims.get("role") != "admin" or claims.get("sub") != os.getenv("ADMIN_EMAIL", "pataplug@gmail.com").strip().lower():
        raise HTTPException(status_code=403, detail="Admin access required.")
    with _account_engine().connect() as db:
        rows = db.execute(text("""SELECT p.user_id::text AS user_id,p.public_name,p.bio,
            u.email,u.phone_e164,p.created_at FROM provider_profiles p
            JOIN platform_users u ON u.id=p.user_id
            WHERE p.verification_status='pending' ORDER BY p.created_at""")).mappings().all()
    return {"count": len(rows), "items": [dict(row) for row in rows]}

@app.patch("/api/admin/providers/{provider_user_id}/verification")
def admin_verify_provider(provider_user_id: str, status: str = Query(..., pattern="^(approved|rejected|suspended)$"),
    authorization: str | None = Header(default=None)) -> dict[str, str]:
    claims = _claims(authorization)
    if claims.get("role") != "admin" or claims.get("sub") != os.getenv("ADMIN_EMAIL", "pataplug@gmail.com").strip().lower():
        raise HTTPException(status_code=403, detail="Admin access required.")
    with _account_engine().begin() as db:
        result = db.execute(text("""UPDATE provider_profiles SET verification_status=:status,
            availability_status=CASE WHEN :status='approved' THEN availability_status ELSE 'offline' END,
            updated_at=NOW() WHERE user_id=:uid"""), {"status": status, "uid": provider_user_id})
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Provider profile not found.")
    return {"user_id": provider_user_id, "verification_status": status}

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


def _authenticated_user(authorization: str | None) -> tuple[dict[str, Any], str]:
    claims = _claims(authorization)
    if claims.get("role") == "admin":
        raise HTTPException(status_code=403, detail="This action requires a customer or provider account.")
    return claims, str(claims.get("sub", ""))

def _request_dict(row: Any) -> dict[str, Any]:
    result = dict(row)
    if result.get("request_data") is not None and isinstance(result["request_data"], str):
        result["request_data"] = json.loads(result["request_data"])
    return result

@app.post("/api/provider/profile")
def save_provider_profile(data: ProviderProfileRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    claims, user_id = _authenticated_user(authorization)
    with _account_engine().begin() as db:
        db.execute(text("""INSERT INTO provider_profiles(user_id, public_name, bio)
            VALUES(:uid, :name, :bio)
            ON CONFLICT(user_id) DO UPDATE SET public_name=EXCLUDED.public_name,
            bio=EXCLUDED.bio, updated_at=NOW()"""), {"uid": user_id, "name": data.public_name.strip(), "bio": data.bio.strip()})
        db.execute(text("""INSERT INTO user_roles(user_id, role) VALUES(:uid, 'provider')
            ON CONFLICT DO NOTHING"""), {"uid": user_id})
        row = db.execute(text("""SELECT public_name,bio,verification_status,availability_status,
            rating,completed_jobs FROM provider_profiles WHERE user_id=:uid"""), {"uid": user_id}).mappings().one()
    return {"profile": dict(row), "message": "Provider profile saved. Verification is required before appearing in customer matching."}

@app.post("/api/provider/offerings")
def add_provider_offering(data: ProviderOfferingRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    _, user_id = _authenticated_user(authorization)
    with _account_engine().begin() as db:
        if not db.execute(text("SELECT 1 FROM provider_profiles WHERE user_id=:uid"), {"uid": user_id}).first():
            raise HTTPException(status_code=409, detail="Create your provider profile first.")
        if not db.execute(text("SELECT 1 FROM service_categories WHERE code=:code AND is_enabled=TRUE"), {"code": data.service_code}).first():
            raise HTTPException(status_code=404, detail="Service module not found.")
        row = db.execute(text("""INSERT INTO provider_offerings(provider_user_id,service_code,title,description,base_price_minor)
            VALUES(:uid,:code,:title,:description,:price)
            ON CONFLICT(provider_user_id,service_code,title) DO UPDATE SET
            description=EXCLUDED.description,base_price_minor=EXCLUDED.base_price_minor,is_active=TRUE
            RETURNING id::text AS id,service_code,title,description,base_price_minor,currency,is_active"""),
            {"uid": user_id, "code": data.service_code, "title": data.title.strip(),
             "description": data.description.strip(), "price": data.base_price_minor}).mappings().one()
    return {"offering": dict(row)}

@app.patch("/api/provider/location")
def update_provider_location(data: ProviderLocationRequest, authorization: str | None = Header(default=None)) -> dict[str, str]:
    _, user_id = _authenticated_user(authorization)
    with _account_engine().begin() as db:
        result = db.execute(text("""UPDATE provider_profiles SET last_latitude=:lat,last_longitude=:lon,
            location_updated_at=NOW(),updated_at=NOW() WHERE user_id=:uid"""),
            {"lat": data.latitude, "lon": data.longitude, "uid": user_id})
        if result.rowcount == 0:
            raise HTTPException(status_code=409, detail="Create your provider profile first.")
    return {"status": "location_updated"}

@app.patch("/api/provider/availability")
def update_provider_availability(data: ProviderAvailabilityRequest, authorization: str | None = Header(default=None)) -> dict[str, str]:
    _, user_id = _authenticated_user(authorization)
    if data.availability_status not in ("offline", "available", "busy"):
        raise HTTPException(status_code=422, detail="Availability must be offline, available or busy.")
    with _account_engine().begin() as db:
        result = db.execute(text("""UPDATE provider_profiles SET availability_status=:status,updated_at=NOW()
            WHERE user_id=:uid"""), {"status": data.availability_status, "uid": user_id})
        if result.rowcount == 0:
            raise HTTPException(status_code=409, detail="Create your provider profile first.")
    return {"availability_status": data.availability_status}

@app.get("/api/providers/nearby")
def nearby_providers(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    service_code: str = Query(default="PDrive", max_length=40),
    radius_km: float = Query(default=25, gt=0, le=100),
    limit: int = Query(default=20, ge=1, le=50),
) -> dict[str, Any]:
    """Find verified providers who opted into availability, using current provider GPS."""
    engine = getattr(app.state, "engine", None)
    if engine is None:
        raise HTTPException(status_code=503, detail="Provider matching requires the platform database.")
    distance = """(6371 * acos(LEAST(1, GREATEST(-1,
        cos(radians(:latitude)) * cos(radians(p.last_latitude)) *
        cos(radians(p.last_longitude) - radians(:longitude)) +
        sin(radians(:latitude)) * sin(radians(p.last_latitude))
    ))))"""
    try:
        with engine.connect() as db:
            rows = db.execute(text(f"""SELECT DISTINCT ON (p.user_id) p.user_id::text AS id,p.public_name AS display_name,
                p.rating,p.completed_jobs,o.id::text AS offering_id,o.title AS service_title,
                o.base_price_minor,o.currency,
                ROUND(({distance})::numeric,1)::float AS distance_km,
                GREATEST(1,CEIL(({distance})/22.0*60))::int AS eta_minutes
                FROM provider_profiles p JOIN provider_offerings o ON o.provider_user_id=p.user_id
                WHERE p.verification_status='approved' AND p.availability_status='available'
                AND o.is_active=TRUE AND o.service_code=:service_code
                AND p.last_latitude IS NOT NULL AND p.last_longitude IS NOT NULL
                AND p.location_updated_at > NOW()-INTERVAL '10 minutes'
                AND ({distance}) <= :radius_km
                ORDER BY p.user_id,({distance}) ASC LIMIT :limit"""), {
                "latitude": latitude, "longitude": longitude, "service_code": service_code,
                "radius_km": radius_km, "limit": limit,
            }).mappings().all()
        return {"count": len(rows), "items": [dict(row) for row in rows],
                "eta_note": "Distance-based estimate only; live traffic routing is not configured."}
    except Exception as exc:
        logger.exception("Nearby provider matching failed")
        raise HTTPException(status_code=503, detail="Nearby provider matching is temporarily unavailable.") from exc

@app.post("/api/requests")
def create_service_request(data: ServiceRequestCreate, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    _, user_id = _authenticated_user(authorization)
    if (data.pickup_latitude is None) != (data.pickup_longitude is None):
        raise HTTPException(status_code=422, detail="Provide both pickup coordinates.")
    if (data.destination_latitude is None) != (data.destination_longitude is None):
        raise HTTPException(status_code=422, detail="Provide both destination coordinates.")
    with _account_engine().begin() as db:
        if not db.execute(text("SELECT 1 FROM service_categories WHERE code=:code AND is_enabled=TRUE"), {"code": data.service_code}).first():
            raise HTTPException(status_code=404, detail="Service module not found.")
        row = db.execute(text("""INSERT INTO service_requests(customer_user_id,service_code,request_data,
            pickup_label,pickup_latitude,pickup_longitude,destination_label,destination_latitude,
            destination_longitude,idempotency_key)
            VALUES(:uid,:code,CAST(:payload AS jsonb),:pickup,:plat,:plon,:destination,:dlat,:dlon,:idem)
            ON CONFLICT(customer_user_id,idempotency_key) DO UPDATE SET idempotency_key=EXCLUDED.idempotency_key
            RETURNING id::text AS id,reference,service_code,status,created_at"""), {
            "uid": user_id, "code": data.service_code, "payload": json.dumps(data.request_data),
            "pickup": data.pickup_label, "plat": data.pickup_latitude, "plon": data.pickup_longitude,
            "destination": data.destination_label, "dlat": data.destination_latitude,
            "dlon": data.destination_longitude, "idem": data.idempotency_key,
        }).mappings().one()
        matched = 0
        if data.pickup_latitude is not None:
            distance = """(6371 * acos(LEAST(1, GREATEST(-1,
                cos(radians(:lat)) * cos(radians(p.last_latitude)) *
                cos(radians(p.last_longitude) - radians(:lon)) +
                sin(radians(:lat)) * sin(radians(p.last_latitude))
            ))))"""
            offers = db.execute(text(f"""SELECT DISTINCT ON (p.user_id) p.user_id,o.base_price_minor,
                GREATEST(1,CEIL(({distance})/22.0*60))::int AS eta
                FROM provider_profiles p JOIN provider_offerings o ON o.provider_user_id=p.user_id
                WHERE o.service_code=:code AND o.is_active=TRUE
                  AND p.verification_status='approved' AND p.availability_status='available'
                  AND p.last_latitude IS NOT NULL AND p.last_longitude IS NOT NULL
                  AND p.location_updated_at > NOW()-INTERVAL '10 minutes'
                  AND ({distance}) <= 25
                  AND (:chosen_provider IS NULL OR p.user_id=:chosen_provider)
            ORDER BY p.user_id,({distance}) ASC"""), {"lat": data.pickup_latitude,
                  "lon": data.pickup_longitude, "code": data.service_code,
                  "chosen_provider": data.selected_provider_user_id}).mappings().all()
            for offer in offers:
                db.execute(text("""INSERT INTO request_offers(request_id,provider_user_id,
                    estimated_arrival_minutes,quoted_amount_minor,expires_at)
                    VALUES(:rid,:uid,:eta,:price,NOW()+INTERVAL '10 minutes')
                    ON CONFLICT(request_id,provider_user_id) DO NOTHING"""),
                    {"rid": row["id"], "uid": str(offer["user_id"]), "eta": offer["eta"], "price": offer["base_price_minor"]})
            matched = len(offers)
    return {"request": dict(row), "matched_providers": matched, "message": "Request saved and sent to matching providers."}

@app.get("/api/provider/requests")
def provider_open_requests(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    _, user_id = _authenticated_user(authorization)
    with _account_engine().connect() as db:
        rows = db.execute(text("""SELECT r.id::text AS id,r.reference,r.service_code,r.request_data,
            r.pickup_label,r.destination_label,r.status,o.estimated_arrival_minutes,
            o.quoted_amount_minor,o.expires_at,r.created_at
            FROM service_requests r LEFT JOIN request_offers o
              ON o.request_id=r.id AND o.provider_user_id=:uid
            WHERE (o.offer_status='pending' AND r.status IN ('searching','offered')
                   AND (o.expires_at IS NULL OR o.expires_at>NOW()))
               OR (r.assigned_provider_user_id=:uid AND r.status IN ('accepted','arriving','in_progress'))
            ORDER BY r.created_at DESC LIMIT 100"""), {"uid": user_id}).mappings().all()
    return {"count": len(rows), "items": [_request_dict(row) for row in rows]}

@app.get("/api/requests")
def list_my_requests(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    claims, user_id = _authenticated_user(authorization)
    with _account_engine().connect() as db:
        rows = db.execute(text("""SELECT r.id::text AS id,r.reference,r.service_code,r.request_data,
            r.pickup_label,r.destination_label,r.status,r.quoted_amount_minor,r.currency,
            r.created_at,r.updated_at,p.public_name AS provider_name
            FROM service_requests r LEFT JOIN provider_profiles p ON p.user_id=r.assigned_provider_user_id
            WHERE r.customer_user_id=:uid OR r.assigned_provider_user_id=:uid
            ORDER BY r.created_at DESC LIMIT 100"""), {"uid": user_id}).mappings().all()
    return {"count": len(rows), "items": [_request_dict(row) for row in rows]}

@app.post("/api/provider/requests/{request_id}/accept")
def accept_service_request(request_id: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    _, user_id = _authenticated_user(authorization)
    with _account_engine().begin() as db:
        profile = db.execute(text("SELECT verification_status,availability_status FROM provider_profiles WHERE user_id=:uid FOR UPDATE"), {"uid": user_id}).mappings().first()
        if not profile or profile["verification_status"] != "approved" or profile["availability_status"] != "available":
            raise HTTPException(status_code=403, detail="Only verified, available providers can accept requests.")
        request = db.execute(text("SELECT id::text AS id,status,customer_user_id::text AS customer_id FROM service_requests WHERE id=:rid FOR UPDATE"), {"rid": request_id}).mappings().first()
        if not request:
            raise HTTPException(status_code=404, detail="Request not found.")
        if request["status"] not in ("searching","offered"):
            raise HTTPException(status_code=409, detail="This request is no longer available.")
        offering = db.execute(text("""SELECT 1 FROM request_offers
            WHERE provider_user_id=:uid AND request_id=:rid AND offer_status='pending'
              AND (expires_at IS NULL OR expires_at>NOW()) FOR UPDATE"""), {"uid": user_id, "rid": request_id}).first()
        if not offering:
            raise HTTPException(status_code=403, detail="This request was not offered to your account or the offer expired.")
        db.execute(text("""UPDATE request_offers SET offer_status='accepted'
            WHERE request_id=:rid AND provider_user_id=:uid"""), {"rid": request_id, "uid": user_id})
        db.execute(text("""UPDATE request_offers SET offer_status='withdrawn'
            WHERE request_id=:rid AND provider_user_id<>:uid AND offer_status='pending'"""), {"rid": request_id, "uid": user_id})
        db.execute(text("""UPDATE service_requests SET assigned_provider_user_id=:uid,status='accepted',
            updated_at=NOW() WHERE id=:rid"""), {"uid": user_id, "rid": request_id})
        db.execute(text("""INSERT INTO request_status_events(request_id,actor_user_id,from_status,to_status,note)
            VALUES(:rid,:uid,:old,'accepted','Provider accepted the request.')"""),
            {"rid": request_id, "uid": user_id, "old": request["status"]})
        db.execute(text("""UPDATE provider_profiles SET availability_status='busy',updated_at=NOW() WHERE user_id=:uid"""), {"uid": user_id})
    return {"request_id": request_id, "status": "accepted"}

@app.patch("/api/requests/{request_id}/status")
def update_request_status(request_id: str, data: RequestStatusUpdate, authorization: str | None = Header(default=None)) -> dict[str, str]:
    claims, user_id = _authenticated_user(authorization)
    allowed_provider = {"accepted": {"arriving","in_progress"}, "arriving": {"in_progress"}, "in_progress": {"completed"}}
    allowed_customer = {"searching": {"cancelled"}, "offered": {"cancelled"}, "accepted": {"cancelled"}}
    with _account_engine().begin() as db:
        row = db.execute(text("""SELECT id::text AS id,customer_user_id::text AS customer_id,
            assigned_provider_user_id::text AS provider_id,status FROM service_requests WHERE id=:rid FOR UPDATE"""),
            {"rid": request_id}).mappings().first()
        if not row:
            raise HTTPException(status_code=404, detail="Request not found.")
        if row["customer_id"] == user_id:
            allowed = allowed_customer
        elif row["provider_id"] == user_id:
            allowed = allowed_provider
        else:
            raise HTTPException(status_code=403, detail="You cannot update this request.")
        if data.status not in allowed.get(row["status"], set()):
            raise HTTPException(status_code=409, detail=f"Cannot move a request from {row['status']} to {data.status}.")
        db.execute(text("""UPDATE service_requests SET status=:status,updated_at=NOW(),
            completed_at=CASE WHEN :status='completed' THEN NOW() ELSE completed_at END WHERE id=:rid"""),
            {"status": data.status, "rid": request_id})
        db.execute(text("""INSERT INTO request_status_events(request_id,actor_user_id,from_status,to_status,note)
            VALUES(:rid,:uid,:old,:new,:note)"""), {"rid": request_id, "uid": user_id,
            "old": row["status"], "new": data.status, "note": data.note.strip()})
        if data.status in ("completed","cancelled"):
            db.execute(text("""UPDATE provider_profiles SET availability_status='available',
                completed_jobs=completed_jobs+CASE WHEN :status='completed' THEN 1 ELSE 0 END,
                updated_at=NOW() WHERE user_id=:uid"""), {"status": data.status, "uid": row["provider_id"]})
    return {"request_id": request_id, "status": data.status}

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
    return HealthResponse(status="ok" if db_state in ("connected", "not_configured") else "degraded",
        service="PataPlug API", version="1.2.0", database=db_state)
