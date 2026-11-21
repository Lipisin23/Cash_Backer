from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_user
from app.core.db import get_db
from app.models import Card, Category, User, UserCard, UserMonthlyLimit
from app.schemas import ErrorOut, LimitPatch, MyCardCategoriesPatch, MyCardCreate, UserCardOut
from app.services.serializers import list_user_cards, resolve_card

router = APIRouter()


def _validate_selected_categories(db: Session, card: Card, raw_codes: list[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for raw in raw_codes:
        code = raw.strip().upper()
        if not code:
            continue
        if code not in seen:
            seen.add(code)
            normalized.append(code)

    if not normalized:
        return []

    if len(normalized) > card.max_selected_categories:
        raise HTTPException(
            status_code=422,
            detail=f"too many selected categories (max {card.max_selected_categories})",
        )

    valid_codes = set(
        db.scalars(select(Category.code).where(Category.code.in_(normalized))).all()
    )
    unknown = [c for c in normalized if c not in valid_codes]
    if unknown:
        raise HTTPException(
            status_code=422,
            detail=f"unknown category code: {unknown[0]}",
        )
    return normalized


@router.get(
    "/my-cards",
    response_model=list[UserCardOut],
    summary="Список карт пользователя",
    description="Возвращает все карты в кошельке текущего пользователя с выбранными категориями и лимитами за текущий месяц.",
    responses={
        401: {"model": ErrorOut, "description": "Требуется авторизация"},
    },
)
def my_cards(db: Session = Depends(get_db), user: User = Depends(require_user)):
    return list_user_cards(db, user)


@router.post(
    "/my-cards",
    response_model=list[UserCardOut],
    status_code=201,
    summary="Добавить карту в кошелёк",
    description="Добавляет карту из каталога в кошелёк пользователя (идемпотентно, если карта уже добавлена).",
    responses={
        401: {"model": ErrorOut, "description": "Требуется авторизация"},
        404: {"model": ErrorOut, "description": "Карта не найдена в каталоге"},
        422: {"model": ErrorOut, "description": "Превышен лимит выбираемых категорий или неизвестный код категории"},
    },
)
def add_my_card(
    payload: MyCardCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    c = resolve_card(db, payload.card_id)
    if not c:
        raise HTTPException(404, "card not found")
    selected = _validate_selected_categories(db, c, payload.selected_category_codes)

    existing = db.scalar(select(UserCard).where(UserCard.user_id == user.id, UserCard.card_id == c.id))
    if not existing:
        row = UserCard(
            user_id=user.id,
            card_id=c.id,
            custom_label=payload.custom_label,
            selected_category_codes=selected,
        )
        db.add(row)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return list_user_cards(db, user)


@router.delete(
    "/my-cards/{item_id}",
    response_model=list[UserCardOut],
    summary="Удалить карту из кошелька",
    description="Удаляет карту из кошелька пользователя по ID записи кошелька, ID карты или slug карты.",
    responses={
        401: {"model": ErrorOut, "description": "Требуется авторизация"},
        404: {"model": ErrorOut, "description": "Карта в кошельке не найдена"},
    },
)
def delete_my_card(
    item_id: str = Path(description="ID записи в кошельке, ID карты или slug карты"),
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


@router.patch(
    "/my-cards/{user_card_id}",
    response_model=list[UserCardOut],
    summary="Обновить выбранные категории карты",
    description="Устанавливает список выбранных на текущий месяц категорий для карты в кошельке.",
    responses={
        401: {"model": ErrorOut, "description": "Требуется авторизация"},
        404: {"model": ErrorOut, "description": "Карта в кошельке не найдена"},
        422: {"model": ErrorOut, "description": "Превышено max_selected_categories или указан неизвестный код категории"},
    },
)
def update_my_card_categories(
    user_card_id: str = Path(description="Числовой ID записи карты в кошельке (`UserCardOut.id`)"),
    payload: MyCardCategoriesPatch = ...,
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
    row.selected_category_codes = _validate_selected_categories(
        db, row.card, payload.selected_category_codes
    )
    db.commit()
    return list_user_cards(db, user)


@router.patch(
    "/my-cards/{user_card_id}/limit",
    response_model=list[UserCardOut],
    summary="Обновить использованный месячный лимит",
    description="Вручную обновляет сумму уже накопленного кэшбэка за текущий месяц (`YYYY-MM`) по карте пользователя.",
    responses={
        401: {"model": ErrorOut, "description": "Требуется авторизация"},
        404: {"model": ErrorOut, "description": "Карта в кошельке не найдена"},
    },
)
def update_limit(
    user_card_id: str = Path(description="Числовой ID записи карты в кошельке (`UserCardOut.id`)"),
    payload: LimitPatch = ...,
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
