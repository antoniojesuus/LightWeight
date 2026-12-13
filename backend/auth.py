"""Password and cookie based authentication."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .database import get_db
from . import models

COOKIE = "lightweight_session"
SESSION_DAYS = 30


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=12, max_length=128)


def password_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)
    return f"pbkdf2_sha256$600000${salt.hex()}${digest.hex()}"


def password_matches(password: str, stored: str) -> bool:
    try:
        _, iterations, salt, digest = stored.split("$")
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(candidate, bytes.fromhex(digest))
    except (ValueError, TypeError):
        return False


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def sign_in(user: models.User, db: Session, response: Response, request: Request):
    token = secrets.token_urlsafe(32)
    db.add(models.LoginSession(
        user_id=user.id, token_hash=token_hash(token),
        expires_at=datetime.utcnow() + timedelta(days=SESSION_DAYS),
    ))
    db.commit()
    response.set_cookie(
        COOKIE, token, max_age=SESSION_DAYS * 86400, httponly=True,
        secure=request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https",
        samesite="lax", path="/",
    )


def current_user(request: Request, db: Session = Depends(get_db)) -> models.User:
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(401, "Sign in required")
    session = db.query(models.LoginSession).filter_by(token_hash=token_hash(token)).first()
    if not session or session.expires_at <= datetime.utcnow():
        raise HTTPException(401, "Session expired; sign in again")
    user = db.get(models.User, session.user_id)
    if not user:
        raise HTTPException(401, "Sign in required")
    return user


def get_user_db(db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    db.info["user_id"] = user.id
    return db
