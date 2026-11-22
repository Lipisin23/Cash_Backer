from datetime import date, datetime
from decimal import Decimal
from urllib.parse import urlparse

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Bank, Card, CashbackRule, Category, PurchaseStat, User, UserCard
from app.schemas import (
    BankOut,
    CardDetailOut,
    CardSummaryOut,
    CashbackRuleOut,
    MonthlyStatsOut,
    PurchaseStatEntryOut,
    TopCategoryOut,
    UserCardOut,
)
from app.services.calculation import format_decimal_2, is_rule_active_on


def serialize_bank(bank: Bank) -> BankOut:
    return BankOut(
        id=str(bank.id),
        slug=bank.slug,
        name=bank.name,
        accent_color=bank.accent_color,
    )


def serialize_rule(rule: CashbackRule) -> CashbackRuleOut:
    return CashbackRuleOut(
        id=str(rule.id),
        card_id=str(rule.card_id),
        category_code=rule.category.code,
        category_name=rule.category.name,
        rate_percent=format_decimal_2(rule.rate_percent),
        monthly_limit_rub=(
            format_decimal_2(rule.monthly_limit_rub) if rule.monthly_limit_rub is not None else None
        ),
        min_purchase_rub=format_decimal_2(rule.min_purchase_rub),
        rounding_mode=rule.rounding_mode,
        valid_from=rule.valid_from,
        valid_to=rule.valid_to,
        requires_monthly_selection=rule.requires_monthly_selection,
        rule_hash=rule.rule_hash,
    )


def _card_top_categories(active_rules: list[CashbackRule]) -> list[TopCategoryOut]:
    non_fallback = [r for r in active_rules if r.category.code != "ALL_PURCHASES"]
    top = sorted(non_fallback, key=lambda r: r.rate_percent, reverse=True)[:3]
    return [
        TopCategoryOut(
            category_code=r.category.code,
            category_name=r.category.name,
            rate_percent=format_decimal_2(r.rate_percent),
        )
        for r in top
    ]


def sanitize_http_url(raw_url: str | None) -> str:
    if not raw_url:
        return ""
    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() in {"http", "https"} and parsed.netloc:
        return cleaned
    return ""


def serialize_card_summary(card: Card, today: date) -> CardSummaryOut:
    active_rules = [r for r in card.rules if is_rule_active_on(r, today)]
    return CardSummaryOut(
        id=str(card.id),
        slug=card.slug,
        name=card.name,
        bank=serialize_bank(card.bank),
        apply_url=sanitize_http_url(card.apply_url),
        is_active=card.is_active,
        requires_category_selection=card.requires_category_selection,
        max_selected_categories=card.max_selected_categories,
        reward_label=card.reward_label,
        is_cash_rub=card.is_cash_rub,
        highlights=card.highlights,
        caveats=list(card.caveats or []),
        top_categories=_card_top_categories(active_rules),
    )


def serialize_card_detail(card: Card, today: date) -> CardDetailOut:
    active_rules = [r for r in card.rules if is_rule_active_on(r, today)]
    expired_count = len(card.rules) - len(active_rules)
    summary = serialize_card_summary(card, today)
    return CardDetailOut(
        **summary.model_dump(),
        rules=[serialize_rule(r) for r in active_rules],
        expired_rules_count=expired_count,
    )


def resolve_card(db: Session, card_id_or_slug: str) -> Card | None:
    query = (
        select(Card)
        .options(joinedload(Card.bank), joinedload(Card.rules).joinedload(CashbackRule.category))
        .where(Card.is_active.is_(True))
    )
    if card_id_or_slug.isdigit():
        card = db.scalar(query.where(Card.id == int(card_id_or_slug)))
        if card:
            return card
    return db.scalar(query.where(Card.slug == card_id_or_slug))


def list_user_cards(db: Session, user: User) -> list[UserCardOut]:
    today = date.today()
    period = today.strftime("%Y-%m")
    rows = (
        db.scalars(
            select(UserCard)
            .options(
                joinedload(UserCard.card).joinedload(Card.bank),
                joinedload(UserCard.card).joinedload(Card.rules).joinedload(CashbackRule.category),
                joinedload(UserCard.limits),
            )
            .where(UserCard.user_id == user.id)
            .order_by(UserCard.id)
        )
        .unique()
        .all()
    )
    out: list[UserCardOut] = []
    for uc in rows:
        limit_row = next((lim for lim in uc.limits if lim.period_ym == period), None)
        used = limit_row.used_cashback_rub if limit_row else Decimal("0.00")
        out.append(
            UserCardOut(
                id=str(uc.id),
                card_id=str(uc.card_id),
                card=serialize_card_detail(uc.card, today),
                custom_label=uc.custom_label,
                selected_category_codes=list(uc.selected_category_codes or []),
                used_cashback_rub=format_decimal_2(used),
                period_ym=period,
            )
        )
    return out


def build_monthly_stats(db: Session, user: User) -> MonthlyStatsOut:
    period = date.today().strftime("%Y-%m")
    month_start = datetime.strptime(f"{period}-01", "%Y-%m-%d")

    purchases_count, total_spent, total_cashback = db.execute(
        select(
            func.count(PurchaseStat.id),
            func.coalesce(func.sum(PurchaseStat.amount_rub), Decimal("0.00")),
            func.coalesce(func.sum(PurchaseStat.cashback_rub), Decimal("0.00")),
        ).where(PurchaseStat.user_id == user.id, PurchaseStat.created_at >= month_start)
    ).one()

    recent_rows = (
        db.scalars(
            select(PurchaseStat)
            .options(joinedload(PurchaseStat.card).joinedload(Card.bank))
            .where(PurchaseStat.user_id == user.id, PurchaseStat.created_at >= month_start)
            .order_by(PurchaseStat.created_at.desc(), PurchaseStat.id.desc())
            .limit(100)
        )
        .all()
    )
    cats = {c.code: c.name for c in db.scalars(select(Category)).all()}
    entries = [
        PurchaseStatEntryOut(
            id=str(r.id),
            card_id=str(r.card_id),
            card_name=r.card.name,
            bank_name=r.card.bank.name,
            category_code=r.category_code,
            category_name=cats.get(r.category_code, r.category_code),
            amount_rub=format_decimal_2(r.amount_rub),
            cashback_rub=format_decimal_2(r.cashback_rub),
            created_at=r.created_at,
        )
        for r in recent_rows
    ]
    return MonthlyStatsOut(
        period_ym=period,
        total_cashback_rub=format_decimal_2(Decimal(total_cashback)),
        total_spent_rub=format_decimal_2(Decimal(total_spent)),
        purchases_count=int(purchases_count or 0),
        recent_purchases=entries,
    )
