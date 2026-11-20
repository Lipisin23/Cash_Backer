from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_user, set_session_cookie
from app.core.db import get_db
from app.core.security import hash_password, new_session_token, normalize_email, verify_password
from app.models import User, UserSession
from app.schemas import AccountOut, LoginRequest, RegisterRequest

router = APIRouter()


@router.post("/auth/register", response_model=AccountOut, status_code=201)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
    existing_user: User | None = Depends(current_user),
):
    email = normalize_email(payload.email)
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(status_code=422, detail="invalid email format")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="email already registered")
    if existing_user and existing_user.email:
        raise HTTPException(status_code=409, detail="account already authenticated")

    token = new_session_token()
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        session_token=token,
    )
    db.add(user)
    db.flush()
    db.add(UserSession(user_id=user.id, token=token))
    db.commit()
    db.refresh(user)
    set_session_cookie(response, token)
    return AccountOut(id=str(user.id), email=user.email, created_at=user.created_at, session_token=token)


@router.post("/auth/login", response_model=AccountOut)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    email = normalize_email(payload.email)
    user = db.scalar(select(User).where(User.email == email))
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="invalid email or password")
    token = new_session_token()
    db.add(UserSession(user_id=user.id, token=token))
    db.commit()
    set_session_cookie(response, token)
    return AccountOut(id=str(user.id), email=user.email, created_at=user.created_at, session_token=token)


@router.post("/auth/logout", status_code=204)
def logout(
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
    session_token: str | None = Cookie(default=None),
    x_session_token: str | None = Header(default=None),
):
    tokens_to_revoke = [t for t in (session_token, x_session_token) if t]
    if tokens_to_revoke:
        db.execute(
            delete(UserSession).where(
                UserSession.user_id == user.id,
                UserSession.token.in_(tokens_to_revoke),
            )
        )
        if user.session_token in tokens_to_revoke:
            user.session_token = new_session_token()
    db.commit()
    response.delete_cookie("session_token")


@router.get("/auth/me", response_model=AccountOut)
def me(user: User = Depends(require_user)):
    if not user.email:
        raise HTTPException(status_code=401, detail="account required")
    return AccountOut(id=str(user.id), email=user.email, created_at=user.created_at)


@router.delete("/auth/me", status_code=204)
def delete_account(
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    if not user.email:
        raise HTTPException(status_code=401, detail="account required")
    db.delete(user)
    db.commit()
    response.delete_cookie("session_token")


@router.post("/session")
def create_session(response: Response, db: Session = Depends(get_db)):
    token = new_session_token()
    user = User(session_token=token)
    db.add(user)
    db.flush()
    db.add(UserSession(user_id=user.id, token=token))
    db.commit()
    set_session_cookie(response, token)
    return {"session_token": token}
