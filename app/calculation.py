from calendar import monthrange
from datetime import date
from decimal import Decimal, ROUND_FLOOR

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Card, CashbackRule, Category, UserCard, UserMonthlyLimit


def floor_rubles(value: Decimal) -> Decimal:
    return value.quantize(Decimal("1"), rounding=ROUND_FLOOR)


def calculate_recommendations(db: Session, category_code: str, amount: Decimal, scope: str = "all", user_id: int | None = None):
    category = db.scalar(select(Category).where(Category.code == category_code.upper()))
    if not category:
        raise ValueError("CATEGORY_NOT_FOUND")
    fallback = db.scalar(select(Category).where(Category.is_fallback.is_(True)))
    owned_ids: set[int] = set()
    if scope == "my_cards" and user_id:
        owned_ids = set(db.scalars(select(UserCard.card_id).where(UserCard.user_id == user_id)))
    cards = db.scalars(select(Card).options(joinedload(Card.bank), joinedload(Card.rules).joinedload(CashbackRule.category)).where(Card.is_active.is_(True))).unique().all()
    today = date.today()
    period = today.strftime("%Y-%m")
    results = []
    for card in cards:
        if scope == "my_cards" and card.id not in owned_ids:
            continue
        active = [r for r in card.rules if r.valid_from <= today and (r.valid_to is None or today < r.valid_to)]
        exact = [r for r in active if r.category_id == category.id]
        candidates = exact or ([r for r in active if fallback and r.category_id == fallback.id] if fallback else [])
        if not candidates:
            continue
        rule = sorted(candidates, key=lambda r: (r.rate_percent, r.valid_from, r.rule_hash), reverse=True)[0]
        if amount < rule.min_purchase_rub:
            cashback = Decimal("0")
        else:
            cashback = floor_rubles(amount * rule.rate_percent / Decimal("100"))
        remaining = rule.monthly_limit_rub
        is_capped = False
        if rule.monthly_limit_rub is not None and user_id:
            uc = db.scalar(select(UserCard).where(UserCard.user_id == user_id, UserCard.card_id == card.id))
            if uc:
                used = db.scalar(select(UserMonthlyLimit.used_cashback_rub).where(UserMonthlyLimit.user_card_id == uc.id, UserMonthlyLimit.period_ym == period)) or Decimal("0")
                remaining = max(Decimal("0"), rule.monthly_limit_rub - used)
                if cashback > remaining:
                    cashback, is_capped = remaining, True
        results.append({"card": card, "rule": rule, "cashback": cashback, "remaining": remaining, "is_capped": is_capped, "is_fallback": not exact})
    results.sort(key=lambda x: (-x["cashback"], -int(x["card"].id in owned_ids), -(x["remaining"] or Decimal("0")), -x["rule"].rate_percent, x["card"].slug))
    return results
