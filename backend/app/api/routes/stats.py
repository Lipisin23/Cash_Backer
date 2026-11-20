from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_user
from app.core.db import get_db
from app.models import PurchaseStat, User, UserCard, UserMonthlyLimit
from app.schemas import MonthlyStatsOut, PurchaseStatCreate
from app.services.serializers import build_monthly_stats, resolve_card

router = APIRouter()


@router.get("/stats", response_model=MonthlyStatsOut)
def get_stats(db: Session = Depends(get_db), user: User = Depends(require_user)):
    return build_monthly_stats(db, user)


@router.post("/stats", response_model=MonthlyStatsOut, status_code=201)
def record_purchase(
    payload: PurchaseStatCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    c = resolve_card(db, payload.card_id)
    if not c:
        raise HTTPException(404, "card not found")
    stat = PurchaseStat(
        user_id=user.id,
        card_id=c.id,
        category_code=payload.category_code.upper(),
        amount_rub=payload.amount_rub,
        cashback_rub=payload.cashback_rub,
    )
    db.add(stat)

    uc = db.scalar(select(UserCard).where(UserCard.user_id == user.id, UserCard.card_id == c.id))
    if uc:
        period = date.today().strftime("%Y-%m")
        limit = db.scalar(
            select(UserMonthlyLimit).where(
                UserMonthlyLimit.user_card_id == uc.id,
                UserMonthlyLimit.period_ym == period,
            )
        )
        if not limit:
            limit = UserMonthlyLimit(user_card_id=uc.id, period_ym=period, used_cashback_rub=Decimal("0.00"))
            db.add(limit)
        limit.used_cashback_rub = (limit.used_cashback_rub or Decimal("0.00")) + payload.cashback_rub

    db.commit()
    return build_monthly_stats(db, user)
