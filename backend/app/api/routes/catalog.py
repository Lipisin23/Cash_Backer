from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.db import get_db
from app.models import Bank, Card, CashbackRule, Category
from app.schemas import CardDetailOut, CardSummaryOut, CategoryOut
from app.services.calculation import is_rule_active_on
from app.services.serializers import resolve_card, serialize_card_detail, serialize_card_summary

router = APIRouter()


@router.get("/categories", response_model=list[CategoryOut])
def categories(db: Session = Depends(get_db)):
    rows = db.scalars(select(Category).order_by(Category.is_fallback, Category.id)).all()
    return [
        CategoryOut(
            id=str(c.id),
            code=c.code,
            name=c.name,
            icon=c.icon,
            is_fallback=c.is_fallback,
        )
        for c in rows
    ]


@router.get("/cards", response_model=list[CardSummaryOut])
def cards(
    category_code: str | None = None,
    bank_slug: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    today = date.today()
    query = (
        select(Card)
        .join(Card.bank)
        .options(joinedload(Card.bank), joinedload(Card.rules).joinedload(CashbackRule.category))
        .where(Card.is_active.is_(True))
    )
    if bank_slug:
        query = query.where(Bank.slug == bank_slug)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(or_(Card.name.ilike(pattern), Bank.name.ilike(pattern)))

    card_rows = db.scalars(query.order_by(Card.id)).unique().all()
    if category_code:
        code_upper = category_code.upper()
        card_rows = [
            c
            for c in card_rows
            if any(is_rule_active_on(r, today) and r.category.code == code_upper for r in c.rules)
        ]

    return [serialize_card_summary(c, today) for c in card_rows]


@router.get("/cards/{card_id}", response_model=CardDetailOut)
def card(card_id: str, db: Session = Depends(get_db)):
    c = resolve_card(db, card_id)
    if not c:
        raise HTTPException(404, "card not found")
    return serialize_card_detail(c, date.today())
