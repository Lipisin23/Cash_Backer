from datetime import timedelta

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_user, set_session_cookie
from app.core.config import settings
from app.core.db import get_db
from app.core.observability import AUTH_EVENTS_TOTAL
from app.core.rate_limit import get_client_ip, rate_limiter
from app.core.security import (
    hash_password,
    hash_session_token,
    new_session_token,
    normalize_email,
    validate_password_strength,
    verify_password,
)
from app.models import User, UserSession, utc_now
from app.schemas import AccountOut, DeleteAccountRequest, ErrorOut, LoginRequest, RegisterRequest

router = APIRouter()


def _create_user_session(db: Session, user: User) -> str:
    now = utc_now()
    db.execute(delete(UserSession).where(UserSession.expires_at <= now))
    raw_token = new_session_token()
    db.add(
        UserSession(
            user_id=user.id,
            token=hash_session_token(raw_token),
            expires_at=now + timedelta(days=settings.session_ttl_days),
        )
    )
    return raw_token


@router.post(
    "/auth/register",
    response_model=AccountOut,
    status_code=201,
    summary="Регистрация аккаунта",
    description=(
        "Создаёт новый аккаунт пользователя с хэшированием пароля (Argon2), "
        "открывает сессию и устанавливает `HttpOnly` cookie `session_token`."
    ),
    responses={
        409: {"model": ErrorOut, "description": "Email уже зарегистрирован или сессия уже авторизована"},
        422: {"model": ErrorOut, "description": "Невалидный email или слабый пароль"},
        429: {"model": ErrorOut, "description": "Превышен лимит попыток регистрации"},
    },
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    existing_user: User | None = Depends(current_user),
):
    ip = get_client_ip(request)
    rate_limiter.check_rate_limit(f"register:ip:{ip}", limit=10, window_seconds=300)

    email = normalize_email(payload.email)
    pwd_error = validate_password_strength(payload.password, email)
    if pwd_error:
        AUTH_EVENTS_TOTAL.labels(action="register", outcome="validation_error").inc()
        raise HTTPException(status_code=422, detail=pwd_error)

    if db.scalar(select(User).where(User.email == email)):
        AUTH_EVENTS_TOTAL.labels(action="register", outcome="conflict").inc()
        raise HTTPException(status_code=409, detail="email already registered")
    if existing_user and existing_user.email:
        AUTH_EVENTS_TOTAL.labels(action="register", outcome="conflict").inc()
        raise HTTPException(status_code=409, detail="account already authenticated")

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        session_token=hash_session_token(new_session_token()),
    )
    db.add(user)
    try:
        db.flush()
        raw_token = _create_user_session(db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        AUTH_EVENTS_TOTAL.labels(action="register", outcome="conflict").inc()
        raise HTTPException(status_code=409, detail="email already registered")

    db.refresh(user)
    set_session_cookie(response, raw_token)
    AUTH_EVENTS_TOTAL.labels(action="register", outcome="success").inc()
    return AccountOut(id=str(user.id), email=user.email, created_at=user.created_at)


@router.post(
    "/auth/login",
    response_model=AccountOut,
    summary="Вход в аккаунт",
    description=(
        "Проверяет email и пароль, создаёт новую серверную сессию и устанавливает "
        "`HttpOnly` cookie `session_token`. После 5 неудачных попыток с одного IP+email "
        "активируется временная блокировка на 5 минут."
    ),
    responses={
        401: {"model": ErrorOut, "description": "Неверный email или пароль"},
        429: {"model": ErrorOut, "description": "Превышен лимит запросов или аккаунт временно заблокирован"},
    },
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    ip = get_client_ip(request)
    email = normalize_email(payload.email)
    rate_limiter.check_rate_limit(f"login:ip:{ip}", limit=20, window_seconds=60)
    failure_key = f"login:fail:{ip}:{email}"
    rate_limiter.ensure_not_locked(failure_key)

    user = db.scalar(select(User).where(User.email == email))
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        rate_limiter.record_failure(failure_key, max_failures=5, window_seconds=900, lockout_seconds=300)
        AUTH_EVENTS_TOTAL.labels(action="login", outcome="failure").inc()
        raise HTTPException(status_code=401, detail="invalid email or password")

    rate_limiter.reset_failures(failure_key)
    raw_token = _create_user_session(db, user)
    db.commit()
    set_session_cookie(response, raw_token)
    AUTH_EVENTS_TOTAL.labels(action="login", outcome="success").inc()
    return AccountOut(id=str(user.id), email=user.email, created_at=user.created_at)


@router.post(
    "/auth/logout",
    status_code=204,
    summary="Выход из аккаунта",
    description="Отзывает текущую серверную сессию в БД и удаляет cookie `session_token`.",
    responses={
        401: {"model": ErrorOut, "description": "Требуется активная сессия"},
    },
)
def logout(
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
    session_token: str | None = Cookie(default=None, include_in_schema=False),
):
    if session_token:
        db.execute(
            delete(UserSession).where(
                UserSession.user_id == user.id,
                UserSession.token == hash_session_token(session_token),
            )
        )
    db.commit()
    response.delete_cookie("session_token", path="/")
    AUTH_EVENTS_TOTAL.labels(action="logout", outcome="success").inc()


@router.get(
    "/auth/me",
    response_model=AccountOut,
    summary="Текущий пользователь",
    description="Возвращает данные авторизованного пользователя по активной cookie-сессии.",
    responses={
        401: {"model": ErrorOut, "description": "Сессия отсутствует или истекла"},
    },
)
def me(user: User = Depends(require_user)):
    if not user.email:
        raise HTTPException(status_code=401, detail="account required")
    return AccountOut(id=str(user.id), email=user.email, created_at=user.created_at)


@router.delete(
    "/auth/me",
    status_code=204,
    summary="Удаление аккаунта",
    description="Безвозвратно удаляет аккаунт пользователя, его карты, лимиты, статистику и сессии после подтверждения пароля.",
    responses={
        401: {"model": ErrorOut, "description": "Неверный пароль или отсутствует активная сессия"},
        429: {"model": ErrorOut, "description": "Превышено количество неудачных попыток подтверждения пароля"},
    },
)
def delete_account(
    payload: DeleteAccountRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    if not user.email or not user.password_hash:
        raise HTTPException(status_code=401, detail="account required")

    ip = get_client_ip(request)
    failure_key = f"delete:fail:{ip}:{user.id}"
    rate_limiter.ensure_not_locked(failure_key)

    if not verify_password(payload.password, user.password_hash):
        rate_limiter.record_failure(failure_key, max_failures=5, window_seconds=900, lockout_seconds=300)
        raise HTTPException(status_code=401, detail="invalid password")

    rate_limiter.reset_failures(failure_key)
    db.delete(user)
    db.commit()
    response.delete_cookie("session_token", path="/")
