from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_user
from app.core.db import get_db
from app.models import Card, CashbackRule, Category, PurchaseStat, User, UserCard, UserMonthlyLimit
from app.schemas import ErrorOut, MonthlyStatsOut, PurchaseStatCreate
from app.services.calculation import _evaluate_card
from app.services.serializers import build_monthly_stats, resolve_card

router = APIRouter()


@router.get(
    "/stats",
    response_model=MonthlyStatsOut,
    summary="Статистика кэшбэка за текущий месяц",
    description="Возвращает суммарные траты, начисленный кэшбэк и историю последних покупок пользователя за текущий месяц (`YYYY-MM`).",
    responses={
        401: {"model": ErrorOut, "description": "Требуется авторизация"},
    },
)
def get_stats(db: Session = Depends(get_db), user: User = Depends(require_user)):
    return build_monthly_stats(db, user)


@router.post(
    "/stats",
    response_model=MonthlyStatsOut,
    status_code=201,
    summary="Зафиксировать покупку",
    description=(
        "Сохраняет покупку в историю текущего месяца и увеличивает использованный месячный лимит "
        "кэшбэка по карте (если карта добавлена в кошелёк). Размер кэшбэка всегда вычисляется сервером "
        "по актуальным правилам карты."
    ),
    responses={
        401: {"model": ErrorOut, "description": "Требуется авторизация"},
        404: {"model": ErrorOut, "description": "Карта не найдена"},
        422: {"model": ErrorOut, "description": "Некорректный код категории или сумма покупки"},
    },
)
def record_purchase(
    payload: PurchaseStatCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    c = resolve_card(db, payload.card_id)
    if not c:
        raise HTTPException(404, "card not found")

    category_code = payload.category_code.strip().upper()
    category = db.scalar(select(Category).where(Category.code == category_code))
    if not category:
        raise HTTPException(422, "invalid category_code")

    card_with_rules = db.scalar(
        select(Card)
        .options(joinedload(Card.rules).joinedload(CashbackRule.category))
        .where(Card.id == c.id)
    )
    uc = db.scalar(select(UserCard).where(UserCard.user_id == user.id, UserCard.card_id == c.id))
    period = date.today().strftime("%Y-%m")
    limit_row = None
    used_cashback = Decimal("0.00")
    if uc:
        limit_row = db.scalar(
            select(UserMonthlyLimit).where(
                UserMonthlyLimit.user_card_id == uc.id,
                UserMonthlyLimit.period_ym == period,
            )
        )
        if limit_row and limit_row.used_cashback_rub is not None:
            used_cashback = limit_row.used_cashback_rub

    eval_result = _evaluate_card(
        card=card_with_rules or c,
        category=category,
        amount=payload.amount_rub,
        user_card=uc,
        used_cashback=used_cashback,
        scope="my_cards" if uc else "catalog",
        today=date.today(),
    )
    computed_cashback = Decimal(eval_result["cashback"]).quantize(Decimal("0.01"))

    stat = PurchaseStat(
        user_id=user.id,
        card_id=c.id,
        category_code=category.code,
        amount_rub=payload.amount_rub,
        cashback_rub=computed_cashback,
    )
    db.add(stat)

    if uc:
        if not limit_row:
            limit_row = UserMonthlyLimit(
                user_card_id=uc.id,
                period_ym=period,
                used_cashback_rub=Decimal("0.00"),
            )
            db.add(limit_row)
        limit_row.used_cashback_rub = (limit_row.used_cashback_rub or Decimal("0.00")) + computed_cashback

    db.commit()
    return build_monthly_stats(db, user)
