import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Generator

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import DateTime, Float, ForeignKey, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./pataplug.db"
    jwt_secret: str = "development-only-change-me"
    frontend_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173"
    openrouter_api_key: str = ""
    nenva_model: str = "openai/gpt-4o-mini"
    nenva_base_url: str = "https://openrouter.ai/api/v1"


settings = Settings()
database_url = settings.database_url
if database_url.startswith("postgres://"):
    database_url = "postgresql+psycopg://" + database_url[len("postgres://"):]
elif database_url.startswith("postgresql://"):
    database_url = "postgresql+psycopg://" + database_url[len("postgresql://"):]

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if database_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(30), default="")
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="customer")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ServiceRequest(Base):
    __tablename__ = "service_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    service: Mapped[str] = mapped_column(String(30), index=True)
    title: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(Text, default="")
    pickup: Mapped[str] = mapped_column(String(255), default="")
    destination: Mapped[str] = mapped_column(String(255), default="")
    amount: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(24), default="requested")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


Base.metadata.create_all(engine)
password_hash = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)

SERVICES = [
    {"id": "pdrive", "name": "PDrive", "description": "Rides, boda bodas, tuk-tuks and car hire"},
    {"id": "pfood", "name": "PFood", "description": "Restaurant discovery, food ordering and delivery"},
    {"id": "psend", "name": "PSend", "description": "Parcel and courier delivery"},
    {"id": "pmart", "name": "PMart", "description": "Marketplace and shopping"},
    {"id": "ppay", "name": "PPay", "description": "Payments and wallet"},
    {"id": "pfix", "name": "PFix", "description": "Repairs and home services"},
    {"id": "pstay", "name": "PStay", "description": "Hotels and accommodation"},
    {"id": "pbook", "name": "PBook", "description": "Appointments and bookings"},
    {"id": "pchat", "name": "PChat", "description": "Messaging and communication"},
    {"id": "pevents", "name": "PEvents", "description": "Events and tickets"},
    {"id": "phome", "name": "PHome", "description": "Property and rentals"},
    {"id": "pwork", "name": "PWork", "description": "Jobs and gigs"},
    {"id": "plearn", "name": "PLearn", "description": "Courses and tutors"},
    {"id": "ptravel", "name": "PTravel", "description": "Travel and experiences"},
    {"id": "phealth", "name": "PHealth", "description": "Healthcare discovery"},
    {"id": "nenva", "name": "Nenva AI", "description": "Intelligent PataPlug assistant"},
]

app = FastAPI(title="PataPlug API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def create_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(status_code=401, detail="Sign in to continue")
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
        user_id = int(payload["sub"])
    except (JWTError, KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Account not found")
    return user


class RegisterInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=30)
    password: str = Field(min_length=10, max_length=128)


class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RequestInput(BaseModel):
    service: str
    title: str = Field(min_length=2, max_length=180)
    description: str = Field(default="", max_length=5000)
    pickup: str = Field(default="", max_length=255)
    destination: str = Field(default="", max_length=255)
    amount: float = Field(default=0, ge=0, le=10_000_000)


class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[dict] = Field(default_factory=list)


def user_json(user: User) -> dict:
    return {"id": user.id, "name": user.name, "email": user.email, "phone": user.phone, "role": user.role}


def request_json(item: ServiceRequest) -> dict:
    return {
        "id": item.id,
        "reference": item.reference,
        "service": item.service,
        "title": item.title,
        "description": item.description,
        "pickup": item.pickup,
        "destination": item.destination,
        "amount": item.amount,
        "status": item.status,
        "created_at": item.created_at.isoformat(),
    }


@app.get("/health")
def health():
    return {"ok": True, "service": "PataPlug API", "version": "2.0.0"}


@app.get("/api/services")
def list_services():
    return SERVICES


@app.post("/api/auth/register")
def register(data: RegisterInput, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(
        name=data.name.strip(),
        email=email,
        phone=data.phone.strip(),
        password_hash=password_hash.hash(data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"access_token": create_token(user), "token_type": "bearer", "user": user_json(user)}


@app.post("/api/auth/login")
def login(data: LoginInput, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if not user or not password_hash.verify(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": create_token(user), "token_type": "bearer", "user": user_json(user)}


@app.get("/api/auth/me")
def me(user: User = Depends(current_user)):
    return user_json(user)


@app.post("/api/requests")
def create_request(data: RequestInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    allowed_services = {service["id"] for service in SERVICES if service["id"] != "nenva"}
    if data.service not in allowed_services:
        raise HTTPException(status_code=400, detail="Unknown service")
    item = ServiceRequest(
        reference="PP-" + secrets.token_hex(5).upper(),
        customer_id=user.id,
        service=data.service,
        title=data.title.strip(),
        description=data.description,
        pickup=data.pickup,
        destination=data.destination,
        amount=data.amount,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return request_json(item)


@app.get("/api/requests")
def list_requests(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = db.scalars(
        select(ServiceRequest)
        .where(ServiceRequest.customer_id == user.id)
        .order_by(ServiceRequest.created_at.desc())
        .limit(100)
    )
    return [request_json(item) for item in items]


@app.post("/api/nenva/chat")
async def nenva_chat(data: ChatInput, user: User = Depends(current_user)):
    if not settings.openrouter_api_key:
        raise HTTPException(status_code=503, detail="Nenva is not configured yet. Add OPENROUTER_API_KEY in the API environment.")
    system = (
        "You are Nenva, the helpful assistant inside PataPlug, a Kenya-first super-app. "
        "PataPlug services include transport, food, parcels, shopping, payments, repairs, stays, "
        "appointments, messaging, events, property, jobs, learning, travel and healthcare discovery. "
        "Be clear, practical and concise. Never claim to have booked, paid, transferred money, "
        "contacted a provider or completed an action unless a connected PataPlug tool confirms it. "
        "Guide users to the relevant service flow when an action needs to be completed."
    )
    messages = [{"role": "system", "content": system}]
    for item in data.history[-12:]:
        role = item.get("role")
        if role in ("user", "assistant"):
            messages.append({"role": role, "content": str(item.get("content", ""))[:4000]})
    messages.append({"role": "user", "content": data.message})
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(
            settings.nenva_base_url.rstrip("/") + "/chat/completions",
            headers={
                "Authorization": "Bearer " + settings.openrouter_api_key,
                "Content-Type": "application/json",
                "HTTP-Referer": settings.frontend_url,
                "X-Title": "PataPlug",
            },
            json={"model": settings.nenva_model, "messages": messages},
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="Nenva's AI provider could not complete the request")
    return {"reply": response.json()["choices"][0]["message"]["content"]}
