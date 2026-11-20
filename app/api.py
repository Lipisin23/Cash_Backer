from datetime import datetime
from decimal import Decimal
from secrets import token_urlsafe

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.calculation import calculate_recommendations
from app.db import get_db
from app.models import Card, Category, User, UserCard, UserMonthlyLimit
from app.schemas import CardOut, CategoryOut, LimitPatch, MyCardCreate, MyCardOut, RecommendationItem, RecommendationOut, RecommendationRequest

router = APIRouter(prefix="/api/v1")


def current_user(db: Session = Depends(get_db), session_token: str | None = Cookie(default=None), x_session_token: str | None = Header(default=None)) -> User | None:
    token = session_token or x_session_token
    return db.scalar(select(User).where(User.session_token == token)) if token else None


def require_user(user: User | None = Depends(current_user)) -> User:
    if not user:
        raise HTTPException(status_code=401, detail="session required")
    return user


@router.get("/categories", response_model=list[CategoryOut])
def categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category).order_by(Category.name)).all()


@router.get("/cards", response_model=list[CardOut])
def cards(category_code: str | None = None, bank_slug: str | None = None, search: str | None = None, db: Session = Depends(get_db)):
    query = select(Card).join(Card.bank).options(joinedload(Card.bank)).where(Card.is_active.is_(True))
    if bank_slug: query = query.where(Card.bank.has(slug=bank_slug))
    if search: query = query.where(Card.name.ilike(f"%{search}%"))
    cards = db.scalars(query.order_by(Card.name)).all()
    return [CardOut(id=c.id, bank_name=c.bank.name, bank_slug=c.bank.slug, slug=c.slug, name=c.name, apply_url=c.apply_url) for c in cards]


@router.get("/cards/{card_id}", response_model=CardOut)
def card(card_id: int, db: Session = Depends(get_db)):
    c = db.scalar(select(Card).options(joinedload(Card.bank)).where(Card.id == card_id, Card.is_active.is_(True)))
    if not c: raise HTTPException(404, "card not found")
    return CardOut(id=c.id, bank_name=c.bank.name, bank_slug=c.bank.slug, slug=c.slug, name=c.name, apply_url=c.apply_url)


@router.post("/recommendations", response_model=RecommendationOut)
def recommendations(payload: RecommendationRequest, db: Session = Depends(get_db), user: User | None = Depends(current_user)):
    if payload.scope == "my_cards" and not user: raise HTTPException(401, "session required for my_cards")
    try: raw = calculate_recommendations(db, payload.category_code, payload.amount_rub, payload.scope, user.id if user else None)
    except ValueError as exc: raise HTTPException(404, str(exc)) from exc
    items = [RecommendationItem(rank=i + 1, card_id=x["card"].id, card_name=x["card"].name, bank_name=x["card"].bank.name, cashback_rub=x["cashback"], applied_rate_percent=x["rule"].rate_percent, is_fallback_rate=x["is_fallback"], is_limit_capped=x["is_capped"], remaining_limit_rub=x["remaining"], valid_until=x["rule"].valid_to, explanation=f"Кэшбэк {x['rule'].rate_percent}%" + (" по fallback-категории" if x["is_fallback"] else "")) for i, x in enumerate(raw)]
    return RecommendationOut(query=payload, top_3=items[:3], all_results=items, calculated_at=datetime.utcnow())


@router.post("/my-cards", response_model=MyCardOut, status_code=201)
def add_my_card(payload: MyCardCreate, response: Response, db: Session = Depends(get_db), user: User = Depends(require_user)):
    c = db.scalar(select(Card).options(joinedload(Card.bank)).where(Card.id == payload.card_id, Card.is_active.is_(True)))
    if not c: raise HTTPException(404, "card not found")
    existing = db.scalar(select(UserCard).where(UserCard.user_id == user.id, UserCard.card_id == c.id))
    if existing: raise HTTPException(409, "card already added")
    row = UserCard(user_id=user.id, card_id=c.id, custom_label=payload.custom_label, selected_category_ids=payload.selected_category_ids)
    db.add(row); db.commit(); db.refresh(row)
    return MyCardOut(id=row.id, card=CardOut(id=c.id, bank_name=c.bank.name, bank_slug=c.bank.slug, slug=c.slug, name=c.name, apply_url=c.apply_url), **payload.model_dump())


@router.get("/my-cards", response_model=list[MyCardOut])
def my_cards(db: Session = Depends(get_db), user: User = Depends(require_user)):
    rows = db.scalars(select(UserCard).options(joinedload(UserCard.card).joinedload(Card.bank)).where(UserCard.user_id == user.id)).all()
    return [MyCardOut(id=r.id, card=CardOut(id=r.card.id, bank_name=r.card.bank.name, bank_slug=r.card.bank.slug, slug=r.card.slug, name=r.card.name, apply_url=r.card.apply_url), card_id=r.card_id, custom_label=r.custom_label, selected_category_ids=r.selected_category_ids) for r in rows]


@router.delete("/my-cards/{my_card_id}", status_code=204)
def delete_my_card(my_card_id: int, db: Session = Depends(get_db), user: User = Depends(require_user)):
    row = db.scalar(select(UserCard).where(UserCard.id == my_card_id, UserCard.user_id == user.id))
    if not row: raise HTTPException(404, "my card not found")
    db.delete(row); db.commit()


@router.patch("/my-cards/{my_card_id}/limit")
def update_limit(my_card_id: int, payload: LimitPatch, db: Session = Depends(get_db), user: User = Depends(require_user)):
    row = db.scalar(select(UserCard).where(UserCard.id == my_card_id, UserCard.user_id == user.id))
    if not row: raise HTTPException(404, "my card not found")
    period = datetime.utcnow().strftime("%Y-%m")
    limit = db.scalar(select(UserMonthlyLimit).where(UserMonthlyLimit.user_card_id == row.id, UserMonthlyLimit.period_ym == period))
    if not limit: limit = UserMonthlyLimit(user_card_id=row.id, period_ym=period); db.add(limit)
    limit.used_cashback_rub = payload.used_cashback_rub; db.commit()
    return {"period_ym": period, "used_cashback_rub": limit.used_cashback_rub}


@router.post("/session")
def create_session(response: Response, db: Session = Depends(get_db)):
    token = token_urlsafe(32); user = User(session_token=token); db.add(user); db.commit()
    response.set_cookie("session_token", token, httponly=True, samesite="lax")
    return {"session_token": token}
