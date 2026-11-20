from datetime import date
from decimal import Decimal, ROUND_FLOOR

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Card, CashbackRule, Category, UserCard, UserMonthlyLimit


def floor_rubles(value: Decimal) -> Decimal:
    return value.quantize(Decimal("1"), rounding=ROUND_FLOOR)


def format_decimal_2(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.01'))}"


def format_whole_rub(value: Decimal) -> str:
    return str(int(floor_rubles(value)))


def is_rule_active_on(rule: CashbackRule, today: date) -> bool:
    return rule.valid_from <= today and (rule.valid_to is None or today < rule.valid_to)


def _evaluate_card(
    card: Card,
    category: Category,
    amount: Decimal,
    user_card: UserCard | None,
    used_cashback: Decimal,
    scope: str,
    today: date,
) -> dict:
    is_user_card = user_card is not None
    active_rules = [r for r in card.rules if is_rule_active_on(r, today)]
    direct_rules = [r for r in active_rules if r.category_id == category.id]
    fallback_rules = [r for r in active_rules if r.category.is_fallback]

    direct_rule = (
        sorted(direct_rules, key=lambda r: (r.rate_percent, r.valid_from, r.rule_hash), reverse=True)[0]
        if direct_rules
        else None
    )
    fallback_rule = (
        sorted(fallback_rules, key=lambda r: (r.rate_percent, r.valid_from, r.rule_hash), reverse=True)[0]
        if fallback_rules
        else None
    )

    chosen_rule: CashbackRule | None = None
    is_fallback = False
    not_selected_note = ""

    if direct_rule is not None:
        selected_codes = set(user_card.selected_category_codes or []) if user_card else set()
        if is_user_card and direct_rule.requires_monthly_selection and category.code not in selected_codes:
            if fallback_rule is not None:
                chosen_rule = fallback_rule
                is_fallback = True
                not_selected_note = f"Категория «{category.name}» не выбрана на месяц — "
            else:
                chosen_rule = None
                not_selected_note = f"Категория «{category.name}» не выбрана на месяц в «Моих картах»"
        else:
            chosen_rule = direct_rule
            is_fallback = direct_rule.category.is_fallback
    elif fallback_rule is not None:
        chosen_rule = fallback_rule
        is_fallback = True

    if chosen_rule is None:
        return {
            "card": card,
            "rule": None,
            "cashback": Decimal("0"),
            "rate_percent": Decimal("0.00"),
            "is_fallback": False,
            "is_capped": False,
            "is_user_card": is_user_card,
            "remaining": Decimal("0.00"),
            "monthly_limit": Decimal("0.00"),
            "valid_until": None,
            "reason_code": "CATEGORY_NOT_SELECTED" if not_selected_note else "CATEGORY_NOT_SUPPORTED",
            "explanation": not_selected_note or f"По категории «{category.name}» нет кэшбэка, а базовой ставки нет",
        }

    monthly_limit = chosen_rule.monthly_limit_rub
    if monthly_limit is None:
        remaining: Decimal | None = None
    elif scope == "my_cards" or is_user_card:
        remaining = max(Decimal("0.00"), monthly_limit - used_cashback)
    else:
        remaining = monthly_limit

    if amount < chosen_rule.min_purchase_rub:
        min_str = (
            str(int(chosen_rule.min_purchase_rub))
            if chosen_rule.min_purchase_rub == chosen_rule.min_purchase_rub.to_integral_value()
            else format_decimal_2(chosen_rule.min_purchase_rub)
        )
        return {
            "card": card,
            "rule": chosen_rule,
            "cashback": Decimal("0"),
            "rate_percent": chosen_rule.rate_percent,
            "is_fallback": is_fallback,
            "is_capped": False,
            "is_user_card": is_user_card,
            "remaining": remaining,
            "monthly_limit": monthly_limit,
            "valid_until": chosen_rule.valid_to,
            "reason_code": "MIN_PURCHASE_NOT_MET",
            "explanation": f"Минимальная сумма покупки для начисления — {min_str} ₽",
        }

    rounded_cashback = floor_rubles(amount * chosen_rule.rate_percent / Decimal("100"))
    remaining_whole = None if remaining is None else floor_rubles(remaining)

    final_cashback = rounded_cashback
    is_capped = False
    if remaining_whole is not None and rounded_cashback > remaining_whole:
        final_cashback = remaining_whole
        is_capped = True

    reason_code = "OK"
    if remaining_whole == Decimal("0") and rounded_cashback > Decimal("0"):
        reason_code = "LIMIT_EXHAUSTED"
    elif is_capped:
        reason_code = "LIMIT_CAPPED"
    elif is_fallback:
        reason_code = "FALLBACK_ALL_PURCHASES"

    cash_str = format_whole_rub(final_cashback)
    if remaining_whole == Decimal("0") and rounded_cashback > Decimal("0"):
        explanation = "Месячный лимит кэшбэка исчерпан — начислится 0 ₽"
    elif is_capped and remaining_whole is not None:
        explanation = (
            f"Начислится {cash_str} ₽ вместо {format_whole_rub(rounded_cashback)} ₽ — "
            "остаток месячного лимита"
        )
    elif monthly_limit is None:
        explanation = f"Начислится {cash_str} ₽ без ограничений по месячному лимиту"
    elif is_fallback:
        explanation = f"{not_selected_note}начислится {cash_str} ₽ по базовой ставке"
    else:
        explanation = f"Начислится {cash_str} ₽ в категории «{category.name}»"

    return {
        "card": card,
        "rule": chosen_rule,
        "cashback": final_cashback,
        "rate_percent": chosen_rule.rate_percent,
        "is_fallback": is_fallback,
        "is_capped": is_capped,
        "is_user_card": is_user_card,
        "remaining": remaining,
        "monthly_limit": monthly_limit,
        "valid_until": chosen_rule.valid_to,
        "reason_code": reason_code,
        "explanation": explanation,
    }


def _sort_key(item: dict):
    rem = item["remaining"]
    rem_sort = (0, Decimal("0")) if rem is None else (1, -rem)
    return (
        -item["cashback"],
        -int(item["is_user_card"]),
        rem_sort,
        -item["rate_percent"],
        item["card"].slug,
    )


def calculate_recommendations(
    db: Session,
    category_code: str,
    amount: Decimal,
    scope: str = "all",
    user_id: int | None = None,
) -> tuple[list[dict], dict | None]:
    category = db.scalar(select(Category).where(Category.code == category_code.upper()))
    if not category:
        raise ValueError("CATEGORY_NOT_FOUND")

    cards = (
        db.scalars(
            select(Card)
            .options(joinedload(Card.bank), joinedload(Card.rules).joinedload(CashbackRule.category))
            .where(Card.is_active.is_(True))
        )
        .unique()
        .all()
    )

    today = date.today()
    period = today.strftime("%Y-%m")

    user_card_map: dict[int, UserCard] = {}
    used_map: dict[int, Decimal] = {}
    if user_id is not None:
        user_cards = db.scalars(select(UserCard).where(UserCard.user_id == user_id)).all()
        user_card_map = {uc.card_id: uc for uc in user_cards}
        if user_cards:
            uc_ids = [uc.id for uc in user_cards]
            limits = db.scalars(
                select(UserMonthlyLimit).where(
                    UserMonthlyLimit.user_card_id.in_(uc_ids),
                    UserMonthlyLimit.period_ym == period,
                )
            ).all()
            used_map = {lim.user_card_id: lim.used_cashback_rub for lim in limits}

    target_cards = [c for c in cards if c.id in user_card_map] if scope == "my_cards" else cards

    results = []
    for card in target_cards:
        uc = user_card_map.get(card.id)
        used = used_map.get(uc.id, Decimal("0.00")) if uc else Decimal("0.00")
        results.append(_evaluate_card(card, category, amount, uc, used, scope, today))
    results.sort(key=_sort_key)

    better_catalog_offer: dict | None = None
    if scope == "my_cards":
        non_user_cards = [c for c in cards if c.id not in user_card_map]
        if non_user_cards:
            catalog_results = [
                _evaluate_card(c, category, amount, None, Decimal("0.00"), "all", today)
                for c in non_user_cards
            ]
            catalog_results.sort(key=_sort_key)
            best_catalog = catalog_results[0]
            best_user_cashback = results[0]["cashback"] if results else Decimal("0")
            if best_catalog["cashback"] > best_user_cashback:
                better_catalog_offer = {
                    "card": best_catalog["card"],
                    "cashback": best_catalog["cashback"],
                    "delta": best_catalog["cashback"] - best_user_cashback,
                    "rate_percent": best_catalog["rate_percent"],
                }

    return results, better_catalog_offer
