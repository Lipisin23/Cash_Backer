from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.db import get_db
from app.models import Bank, Card, CashbackRule, Category
from app.schemas import CardDetailOut, CardSummaryOut, CategoryOut, ErrorOut
from app.services.calculation import is_rule_active_on
from app.services.serializers import resolve_card, serialize_card_detail, serialize_card_summary

router = APIRouter()


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@router.get(
    "/categories",
    response_model=list[CategoryOut],
    summary="Список категорий покупок",
    description="Возвращает все доступные категории покупок (включая базовую категорию `ALL_PURCHASES`).",
)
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


@router.get(
    "/cards",
    response_model=list[CardSummaryOut],
    summary="Каталог банковских карт",
    description="Возвращает список активных карт с фильтрацией по категории, банку и поисковому запросу.",
)
def cards(
    category_code: str | None = Query(
        default=None,
        max_length=80,
        description="Фильтр по коду категории с активным правилом (например, `SUPERMARKETS`)",
    ),
    bank_slug: str | None = Query(
        default=None,
        max_length=80,
        description="Фильтр по slug банка (например, `t-bank`, `vtb`)",
    ),
    search: str | None = Query(
        default=None,
        max_length=100,
        description="Поиск по названию карты или банка",
    ),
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
        query = query.where(Bank.slug == bank_slug.strip())
    if search:
        cleaned = search.strip()
        if cleaned:
            pattern = f"%{_escape_like(cleaned)}%"
            query = query.where(
                or_(
                    Card.name.ilike(pattern, escape="\\"),
                    Bank.name.ilike(pattern, escape="\\"),
                )
            )

    card_rows = db.scalars(query.order_by(Card.id)).unique().all()
    if category_code:
        code_upper = category_code.strip().upper()
        card_rows = [
            c
            for c in card_rows
            if any(is_rule_active_on(r, today) and r.category.code == code_upper for r in c.rules)
        ]

    return [serialize_card_summary(c, today) for c in card_rows]


@router.get(
    "/cards/{card_id}",
    response_model=CardDetailOut,
    summary="Детальная информация о карте",
    description="Возвращает полную карточку карты с актуальными на текущую дату правилами кэшбэка.",
    responses={
        404: {"model": ErrorOut, "description": "Карта не найдена"},
    },
)
def card(
    card_id: str = Path(description="Числовой ID или slug карты (например, `tbank-black`)"),
    db: Session = Depends(get_db),
):
    c = resolve_card(db, card_id)
    if not c:
        raise HTTPException(404, "card not found")
    return serialize_card_detail(c, date.today())
