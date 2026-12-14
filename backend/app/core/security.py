import os
from datetime import datetime, timezone
from fastapi import Depends, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.orm import Session
import jwt
from app.db.session import get_db

SESSION_COOKIE = "pataplug_session"
SESSION_ALGORITHM = "HS256"


def session_secret() -> str:
    secret = (
        os.getenv("SESSION_SECRET_KEY")
        or os.getenv("SECRET_KEY")
        or os.getenv("JWT_SECRET")
        or ""
    ).strip()
    if len(secret) < 32:
        raise HTTPException(
            status_code=503,
            detail="PataPlug session signing secret is not configured. Set SESSION_SECRET_KEY, SECRET_KEY or JWT_SECRET.",
        )
    return secret


def get_current_user(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Please sign in")
    try:
        claims = jwt.decode(token, session_secret(), algorithms=[SESSION_ALGORITHM])
        user_id = str(claims["sub"])
        session_id = str(claims["jti"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Session expired. Please sign in again.")

    row = db.execute(
        text("""
            select u.id, u.email, u.full_name, u.email_verified, u.active,
                   coalesce(p.role, 'customer') as role,
                   s.expires_at, s.revoked_at, s.user_agent
            from public.users u
            left join public.profiles p on p.id = u.id
            join public.user_sessions s on s.user_id = u.id
            where u.id = :user_id and s.id = :session_id
        """),
        {"user_id": user_id, "session_id": session_id},
    ).mappings().first()

    if not row or not row["active"]:
        raise HTTPException(status_code=401, detail="This session is no longer valid. Please sign in again.")
    expiry = row["expires_at"]
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    if row["revoked_at"] is not None or expiry <= datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="This session has expired or been revoked. Please sign in again.")

    current_agent = request.headers.get("user-agent", "")[:500]
    if row["user_agent"] and current_agent and row["user_agent"] != current_agent:
        db.execute(
            text("update public.user_sessions set revoked_at = now() where id = :session_id"),
            {"session_id": session_id},
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Your session changed. Please sign in again.")

    return {
        "id": str(row["id"]),
        "email": row["email"],
        "full_name": row["full_name"] or "",
        "email_verified": bool(row["email_verified"]),
        "role": row["role"],
        "active": bool(row["active"]),
    }
