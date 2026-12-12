from fastapi import Cookie, Depends, HTTPException, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.core.security import hash_session_token
from app.models import User, UserSession, utc_now


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        "session_token",
        token,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        max_age=settings.session_ttl_days * 24 * 60 * 60,
        path="/",
    )


def _find_user_by_token(db: Session, raw_token: str) -> User | None:
    token_hash = hash_session_token(raw_token)
    now = utc_now()
    session_row = db.scalar(
        select(UserSession).where(UserSession.token == token_hash)
    )
    if session_row is None:
        return None
    if session_row.expires_at <= now:
        db.execute(delete(UserSession).where(UserSession.id == session_row.id))
        db.commit()
        return None
    return db.scalar(select(User).where(User.id == session_row.user_id))


def current_user(
    db: Session = Depends(get_db),
    session_token: str | None = Cookie(default=None, include_in_schema=False),
) -> User | None:
    if not session_token:
        return None
    user = _find_user_by_token(db, session_token)
    if user is None or not user.email:
        return None
    return user


def require_user(user: User | None = Depends(current_user)) -> User:
    if not user:
        raise HTTPException(status_code=401, detail="session required")
    return user
