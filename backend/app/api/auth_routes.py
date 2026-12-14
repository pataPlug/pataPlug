import os
import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field
from pwdlib import PasswordHash
import bcrypt
import jwt
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import SESSION_COOKIE, SESSION_ALGORITHM, session_secret, get_current_user

router = APIRouter(prefix="/auth", tags=["authentication"])
password_hasher = PasswordHash.recommended()
SESSION_HOURS = 24


class RegisterInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


def _user_payload(row):
    return {
        "id": str(row["id"]),
        "name": row["full_name"] or "",
        "full_name": row["full_name"] or "",
        "email": row["email"],
        "email_verified": bool(row["email_verified"]),
        "role": row["role"] or "customer",
        "active": bool(row["active"]),
    }


def _new_session(db: Session, user_id: str, request: Request, response: Response):
    signing_secret = session_secret()
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=SESSION_HOURS)
    session_id = secrets.token_urlsafe(32)
    db.execute(
        text("""
            insert into public.user_sessions(id,user_id,expires_at,source_ip,user_agent)
            values(:id,:user_id,:expires_at,:source_ip,:user_agent)
        """),
        {
            "id": session_id,
            "user_id": user_id,
            "expires_at": expires,
            "source_ip": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", "")[:500],
        },
    )
    db.commit()
    token = jwt.encode(
        {"sub": user_id, "jti": session_id, "iat": now, "exp": expires},
        signing_secret,
        algorithm=SESSION_ALGORITHM,
    )
    forwarded_proto = request.headers.get("x-forwarded-proto", "")
    secure_cookie = os.getenv("APP_ENV", "development").lower() == "production" or request.url.scheme == "https" or forwarded_proto.split(",")[0].strip() == "https"
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=SESSION_HOURS * 60 * 60,
        path="/",
    )


def _load_user(db: Session, email: str):
    return db.execute(
        text("""
            select u.id,u.email,u.full_name,u.password_hash,u.legacy_password_hash,
                   u.email_verified,u.active,coalesce(p.role,'customer') as role
            from public.users u
            left join public.profiles p on p.id=u.id
            where lower(u.email)=:email
        """),
        {"email": email.lower().strip()},
    ).mappings().first()


@router.post("/register", status_code=201)
def register(payload: RegisterInput, request: Request, response: Response, db: Session = Depends(get_db)):
    session_secret()
    email = str(payload.email).lower().strip()
    existing = _load_user(db, email)
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists. Sign in instead.")

    user = db.execute(
        text("""
            insert into public.users(id,email,full_name,password_hash,email_verified,active)
            values(gen_random_uuid(),:email,:name,:password_hash,true,true)
            on conflict do nothing
            returning id,email,full_name,email_verified,active
        """),
        {
            "email": email,
            "name": payload.name.strip(),
            "password_hash": password_hasher.hash(payload.password),
        },
    ).mappings().first()
    if not user:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists. Sign in instead.")
    db.execute(
        text("""
            insert into public.profiles(id,full_name,role)
            values(:id,:name,'customer')
            on conflict(id) do update set full_name=excluded.full_name
        """),
        {"id": str(user["id"]), "name": payload.name.strip()},
    )
    db.commit()
    row = _load_user(db, email)
    _new_session(db, str(user["id"]), request, response)
    return {"user": _user_payload(row)}


@router.post("/admin/login")
def admin_login(payload: LoginInput, request: Request, response: Response, db: Session = Depends(get_db)):
    """Authenticate the single platform administrator using server-only Render secrets."""
    configured_email = os.getenv("ADMIN_EMAIL", "pataplug@gmail.com").strip().lower()
    configured_password = os.getenv("ADMIN_PASSWORD", "")
    supplied_email = str(payload.email).strip().lower()

    if not configured_password or len(configured_password) < 12:
        raise HTTPException(status_code=503, detail="Administrator sign-in is not configured.")
    if supplied_email != configured_email or not secrets.compare_digest(payload.password, configured_password):
        raise HTTPException(status_code=401, detail="Administrator email or password is incorrect.")

    session_secret()
    existing = _load_user(db, configured_email)
    hashed_password = password_hasher.hash(configured_password)

    if existing:
        user_id = str(existing["id"])
        db.execute(
            text("""update public.users
                    set password_hash=:password_hash, legacy_password_hash=null,
                        email_verified=true, active=true, updated_at=now()
                    where id=:id"""),
            {"password_hash": hashed_password, "id": user_id},
        )
    else:
        created = db.execute(
            text("""insert into public.users(email,full_name,password_hash,email_verified,active)
                    values(:email,'PataPlug Administrator',:password_hash,true,true)
                    returning id"""),
            {"email": configured_email, "password_hash": hashed_password},
        ).scalar_one()
        user_id = str(created)

    db.execute(
        text("""insert into public.profiles(id,full_name,role)
                values(:id,'PataPlug Administrator','admin')
                on conflict(id) do update
                set role='admin', full_name='PataPlug Administrator'"""),
        {"id": user_id},
    )
    db.commit()

    row = _load_user(db, configured_email)
    _new_session(db, user_id, request, response)
    return {"user": _user_payload(row)}


@router.post("/login")
def login(payload: LoginInput, request: Request, response: Response, db: Session = Depends(get_db)):
    session_secret()
    row = _load_user(db, str(payload.email).lower().strip())
    if not row or not row["active"]:
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")

    valid = False
    stored_hash = row["password_hash"]
    if stored_hash:
        try:
            valid = password_hasher.verify(payload.password, stored_hash)
        except Exception:
            valid = False

    legacy_hash = row["legacy_password_hash"]
    if not valid and legacy_hash:
        try:
            valid = bcrypt.checkpw(payload.password.encode("utf-8"), legacy_hash.encode("utf-8"))
        except (ValueError, TypeError):
            valid = False
        if valid:
            db.execute(
                text("update public.users set password_hash=:password_hash,legacy_password_hash=null where id=:id"),
                {"password_hash": password_hasher.hash(payload.password), "id": str(row["id"])},
            )
            db.commit()

    if not valid:
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")

    _new_session(db, str(row["id"]), request, response)
    return {"user": _user_payload(row)}


@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    return {"user": user}


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        try:
            claims = jwt.decode(
                token,
                session_secret(),
                algorithms=[SESSION_ALGORITHM],
                options={"verify_exp": False},
            )
            session_id = str(claims.get("jti") or "")
            if session_id:
                db.execute(
                    text("update public.user_sessions set revoked_at=now() where id=:id and revoked_at is null"),
                    {"id": session_id},
                )
                db.commit()
        except (jwt.PyJWTError, HTTPException):
            pass
    forwarded_proto = request.headers.get("x-forwarded-proto", "")
    secure_cookie = os.getenv("APP_ENV", "development").lower() == "production" or request.url.scheme == "https" or forwarded_proto.split(",")[0].strip() == "https"
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        secure=secure_cookie,
        httponly=True,
        samesite="lax",
    )
    return {"ok": True}
