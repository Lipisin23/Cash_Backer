from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import require_user
from app.core.db import get_db
from app.models import User, UserCard, UserMonthlyLimit
from app.schemas import LimitPatch, MyCardCategoriesPatch, MyCardCreate, UserCardOut
from app.services.calculation import is_rule_active_on
from app.services.serializers import list_user_cards, resolve_card

router = APIRouter()


@router.get("/my-cards", response_model=list[UserCardOut])
def my_cards(db: Session = Depends(get_db), user: User = Depends(require_user)):
    return list_user_cards(db, user)


@router.post("/my-cards", response_model=list[UserCardOut], status_code=201)
def add_my_card(
    payload: MyCardCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    c = resolve_card(db, payload.card_id)
    if not c:
        raise HTTPException(404, "card not found")
    existing = db.scalar(select(UserCard).where(UserCard.user_id == user.id, UserCard.card_id == c.id))
    if not existing:
        selected = list(payload.selected_category_codes)
        if not selected and c.requires_category_selection:
            today = date.today()
            selectable = [
                r.category.code
                for r in c.rules
                if is_rule_active_on(r, today) and r.requires_monthly_selection
            ]
            selected = selectable[: c.max_selected_categories]
        row = UserCard(
            user_id=user.id,
            card_id=c.id,
            custom_label=payload.custom_label,
            selected_category_codes=selected,
        )
        db.add(row)
        db.commit()
    return list_user_cards(db, user)


@router.delete("/my-cards/{item_id}", response_model=list[UserCardOut])
def delete_my_card(
    item_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    row = None
    if item_id.isdigit():
        num = int(item_id)
        row = db.scalar(
            select(UserCard).where(
                UserCard.user_id == user.id,
                or_(UserCard.id == num, UserCard.card_id == num),
            )
        )
    else:
        card_obj = resolve_card(db, item_id)
        if card_obj:
            row = db.scalar(
                select(UserCard).where(UserCard.user_id == user.id, UserCard.card_id == card_obj.id)
            )
    if not row:
        raise HTTPException(404, "my card not found")
    db.delete(row)
    db.commit()
    return list_user_cards(db, user)


@router.patch("/my-cards/{user_card_id}", response_model=list[UserCardOut])
def update_my_card_categories(
    user_card_id: str,
    payload: MyCardCategoriesPatch,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    if not user_card_id.isdigit():
        raise HTTPException(404, "my card not found")
    row = db.scalar(
        select(UserCard).where(UserCard.id == int(user_card_id), UserCard.user_id == user.id)
    )
    if not row:
        raise HTTPException(404, "my card not found")
    row.selected_category_codes = list(payload.selected_category_codes)
    db.commit()
    return list_user_cards(db, user)


@router.patch("/my-cards/{user_card_id}/limit", response_model=list[UserCardOut])
def update_limit(
    user_card_id: str,
    payload: LimitPatch,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    if not user_card_id.isdigit():
        raise HTTPException(404, "my card not found")
    row = db.scalar(
        select(UserCard).where(UserCard.id == int(user_card_id), UserCard.user_id == user.id)
    )
    if not row:
        raise HTTPException(404, "my card not found")
    period = date.today().strftime("%Y-%m")
    limit = db.scalar(
        select(UserMonthlyLimit).where(
            UserMonthlyLimit.user_card_id == row.id,
            UserMonthlyLimit.period_ym == period,
        )
    )
    if not limit:
        limit = UserMonthlyLimit(user_card_id=row.id, period_ym=period)
        db.add(limit)
    limit.used_cashback_rub = payload.used_cashback_rub
    db.commit()
    return list_user_cards(db, user)
