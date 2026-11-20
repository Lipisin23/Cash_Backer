from datetime import date
from decimal import Decimal

from fastapi import Cookie, Depends, Header, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.models import Card, User, UserCard, UserMonthlyLimit, UserSession

STARTER_USER_CARDS = [
    ("apelsinovaya-x5", "Для Пятёрочки и Перекрёстка", ["CAFE", "PHARMACY"], Decimal("450.00")),
    ("tbank-black", "Основная дебетовая", ["SUPERMARKETS", "CAFE", "TAXI", "PHARMACY"], Decimal("300.00")),
    ("ozon-karta", "Для Ozon и повышенных категорий", ["CAFE", "CLOTHING", "ELECTRONICS"], Decimal("1420.00")),
    ("raiffeisen-cashback", "На крупные покупки без лимита", [], Decimal("0.00")),
]


def seed_starter_cards_for_user(db: Session, user: User) -> None:
    slugs = [slug for slug, *_ in STARTER_USER_CARDS]
    cards = db.scalars(select(Card).where(Card.slug.in_(slugs), Card.is_active.is_(True))).all()
    by_slug = {c.slug: c for c in cards}
    period = date.today().strftime("%Y-%m")
    for slug, label, selected_codes, used_rub in STARTER_USER_CARDS:
        card = by_slug.get(slug)
        if not card:
            continue
        uc = UserCard(
            user_id=user.id,
            card_id=card.id,
            custom_label=label,
            selected_category_codes=list(selected_codes),
        )
        db.add(uc)
        db.flush()
        if used_rub > Decimal("0"):
            db.add(UserMonthlyLimit(user_card_id=uc.id, period_ym=period, used_cashback_rub=used_rub))
    db.commit()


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
            seed_starter_cards_for_user(db, user)
        except IntegrityError:
            db.rollback()
            user = _find_user_by_token(db, x_session_token)
    return user


def require_user(user: User | None = Depends(current_user)) -> User:
    if not user:
        raise HTTPException(status_code=401, detail="session required")
    return user
