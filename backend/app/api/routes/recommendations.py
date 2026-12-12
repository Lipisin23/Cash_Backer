import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.db import get_db
from app.core.observability import RECOMMENDATION_AMOUNT_RUB, RECOMMENDATIONS_TOTAL
from app.models import User, utc_now
from app.schemas import (
    BetterCatalogOfferOut,
    ErrorOut,
    RecommendationItem,
    RecommendationOut,
    RecommendationQueryOut,
    RecommendationRequest,
)
from app.services.calculation import calculate_recommendations, format_decimal_2, format_whole_rub
from app.services.serializers import sanitize_http_url

router = APIRouter()
logger = logging.getLogger("cashbacker.recommendations")


@router.post(
    "/recommendations",
    response_model=RecommendationOut,
    summary="Расчёт и подбор лучших карт",
    description=(
        "Рассчитывает кэшбэк для заданной категории и суммы покупки (округление `FLOOR_RUB`, "
        "учёт минимального чека, выбранных категорий и остатка месячного лимита). "
        "В режиме `scope='my_cards'` требует активную cookie-сессию и дополнительно возвращает "
        "`better_catalog_offer`, если в каталоге есть более выгодная карта."
    ),
    responses={
        401: {"model": ErrorOut, "description": "Для режима scope='my_cards' требуется авторизация"},
        404: {"model": ErrorOut, "description": "Указанная категория не найдена"},
    },
)
def recommendations(
    payload: RecommendationRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(current_user),
):
    if payload.scope == "my_cards" and not user:
        RECOMMENDATIONS_TOTAL.labels(
            category="UNKNOWN", scope=payload.scope, status="unauthorized"
        ).inc()
        raise HTTPException(401, "session required for my_cards")
    try:
        raw, offer = calculate_recommendations(
            db,
            payload.category_code,
            payload.amount_rub,
            payload.scope,
            user.id if user else None,
        )
    except ValueError as exc:
        RECOMMENDATIONS_TOTAL.labels(
            category="UNKNOWN", scope=payload.scope, status="not_found"
        ).inc()
        raise HTTPException(404, str(exc)) from exc

    normalized_category = payload.category_code.upper()
    RECOMMENDATIONS_TOTAL.labels(
        category=normalized_category, scope=payload.scope, status="ok"
    ).inc()
    RECOMMENDATION_AMOUNT_RUB.observe(float(payload.amount_rub))
    logger.info(
        "recommendation_calculated",
        extra={"category": normalized_category, "scope": payload.scope},
    )

    items = [
        RecommendationItem(
            rank=i + 1,
            card_id=str(x["card"].id),
            card_slug=x["card"].slug,
            card_name=x["card"].name,
            bank_name=x["card"].bank.name,
            bank_slug=x["card"].bank.slug,
            bank_accent=x["card"].bank.accent_color,
            reward_label=x["card"].reward_label,
            is_cash_rub=x["card"].is_cash_rub,
            cashback_rub=format_whole_rub(x["cashback"]),
            applied_rate_percent=format_decimal_2(x["rate_percent"]),
            is_fallback_rate=x["is_fallback"],
            is_limit_capped=x["is_capped"],
            is_user_card=x["is_user_card"],
            remaining_limit_rub=(
                format_decimal_2(x["remaining"]) if x["remaining"] is not None else None
            ),
            monthly_limit_rub=(
                format_decimal_2(x["monthly_limit"]) if x["monthly_limit"] is not None else None
            ),
            valid_until=x["valid_until"],
            explanation=x["explanation"],
            reason_code=x["reason_code"],
            apply_url=sanitize_http_url(x["card"].apply_url),
        )
        for i, x in enumerate(raw)
    ]

    better_offer_out = None
    if offer is not None:
        better_offer_out = BetterCatalogOfferOut(
            card_id=str(offer["card"].id),
            card_name=offer["card"].name,
            bank_name=offer["card"].bank.name,
            cashback_rub=format_whole_rub(offer["cashback"]),
            delta_rub=format_whole_rub(offer["delta"]),
            applied_rate_percent=format_decimal_2(offer["rate_percent"]),
            apply_url=sanitize_http_url(offer["card"].apply_url),
        )

    return RecommendationOut(
        query=RecommendationQueryOut(
            category=payload.category_code,
            amount_rub=format_decimal_2(payload.amount_rub),
            scope=payload.scope,
        ),
        top_3=items[:3],
        all_results=items,
        better_catalog_offer=better_offer_out,
        calculated_at=utc_now(),
    )
