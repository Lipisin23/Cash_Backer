from fastapi import Cookie, Depends, Header, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.models import User, UserSession


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        "session_token",
        token,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,
    )


def _find_user_by_token(db: Session, token: str) -> User | None:
    user = db.scalar(
        select(User).join(UserSession).where(UserSession.token == token)
    )
    if user is not None:
        return user
    return db.scalar(select(User).where(User.session_token == token))


def current_user(
    db: Session = Depends(get_db),
    session_token: str | None = Cookie(default=None),
    x_session_token: str | None = Header(default=None),
) -> User | None:
    if session_token:
        user = _find_user_by_token(db, session_token)
        if user is not None:
            return user
    if not x_session_token:
        return None
    user = _find_user_by_token(db, x_session_token)
    if user is None:
        user = User(session_token=x_session_token)
        db.add(user)
        try:
            db.flush()
            db.add(UserSession(user_id=user.id, token=x_session_token))
            db.commit()
            db.refresh(user)
        except IntegrityError:
            db.rollback()
            user = _find_user_by_token(db, x_session_token)
    return user


def require_user(user: User | None = Depends(current_user)) -> User:
    if not user:
        raise HTTPException(status_code=401, detail="session required")
    return user
