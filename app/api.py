from datetime import date, datetime
from decimal import Decimal
from secrets import token_urlsafe

from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.calculation import (
    calculate_recommendations,
    format_decimal_2,
    format_whole_rub,
    is_rule_active_on,
)
from app.db import get_db
from app.models import (
    Bank,
    Card,
    CashbackRule,
    Category,
    PurchaseStat,
    User,
    UserCard,
    UserMonthlyLimit,
)
from app.schemas import (
    BankOut,
    BetterCatalogOfferOut,
    CardDetailOut,
    CardSummaryOut,
    CashbackRuleOut,
    CategoryOut,
    LimitPatch,
    MonthlyStatsOut,
    MyCardCategoriesPatch,
    MyCardCreate,
    PurchaseStatCreate,
    PurchaseStatEntryOut,
    RecommendationItem,
    RecommendationOut,
    RecommendationQueryOut,
    RecommendationRequest,
    TopCategoryOut,
    UserCardOut,
)

router = APIRouter(prefix="/api/v1")

STARTER_USER_CARDS = [
    ("apelsinovaya-x5", "Для Пятёрочки и Перекрёстка", ["CAFE", "PHARMACY"], Decimal("450.00")),
    ("tbank-black", "Основная дебетовая", ["SUPERMARKETS", "CAFE", "TAXI", "PHARMACY"], Decimal("300.00")),
    ("ozon-karta", "Для Ozon и повышенных категорий", ["CAFE", "CLOTHING", "ELECTRONICS"], Decimal("1420.00")),
    ("raiffeisen-cashback", "На крупные покупки без лимита", [], Decimal("0.00")),
]


def _seed_starter_cards_for_user(db: Session, user: User) -> None:
    slugs = [slug for slug, *_ in STARTER_USER_CARDS]
    cards = db.scalars(select(Card).where(Card.slug.in_(slugs), Card.is_active.is_(True))).all()
    by_slug = {c.slug: c for c in cards}
    period = date.today().strftime("%Y-%m")
    for slug, label, selected_codes, used_rub in STARTER_USER_CARDS:
        card = by_slug.get(slug)
        if not card:
            continue
        uc = UserCard(
            user_id=user.id,
            card_id=card.id,
            custom_label=label,
            selected_category_codes=list(selected_codes),
        )
        db.add(uc)
        db.flush()
        if used_rub > Decimal("0"):
            db.add(UserMonthlyLimit(user_card_id=uc.id, period_ym=period, used_cashback_rub=used_rub))
    db.commit()


def current_user(
    db: Session = Depends(get_db),
    session_token: str | None = Cookie(default=None),
    x_session_token: str | None = Header(default=None),
) -> User | None:
    token = x_session_token or session_token
    if not token:
        return None
    user = db.scalar(select(User).where(User.session_token == token))
    if user is None and x_session_token:
        user = User(session_token=token)
        db.add(user)
        db.commit()
        db.refresh(user)
        _seed_starter_cards_for_user(db, user)
    return user


def require_user(user: User | None = Depends(current_user)) -> User:
    if not user:
        raise HTTPException(status_code=401, detail="session required")
    return user


def _serialize_bank(bank: Bank) -> BankOut:
    return BankOut(
        id=str(bank.id),
        slug=bank.slug,
        name=bank.name,
        accent_color=bank.accent_color,
    )


def _serialize_rule(rule: CashbackRule) -> CashbackRuleOut:
    return CashbackRuleOut(
        id=str(rule.id),
        card_id=str(rule.card_id),
        category_code=rule.category.code,
        category_name=rule.category.name,
        rate_percent=format_decimal_2(rule.rate_percent),
        monthly_limit_rub=format_decimal_2(rule.monthly_limit_rub) if rule.monthly_limit_rub is not None else None,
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


def _serialize_card_summary(card: Card, today: date) -> CardSummaryOut:
    active_rules = [r for r in card.rules if is_rule_active_on(r, today)]
    return CardSummaryOut(
        id=str(card.id),
        slug=card.slug,
        name=card.name,
        bank=_serialize_bank(card.bank),
        apply_url=card.apply_url or "",
        is_active=card.is_active,
        requires_category_selection=card.requires_category_selection,
        max_selected_categories=card.max_selected_categories,
        reward_label=card.reward_label,
        is_cash_rub=card.is_cash_rub,
        highlights=card.highlights,
        caveats=list(card.caveats or []),
        top_categories=_card_top_categories(active_rules),
    )


def _serialize_card_detail(card: Card, today: date) -> CardDetailOut:
    active_rules = [r for r in card.rules if is_rule_active_on(r, today)]
    expired_count = len(card.rules) - len(active_rules)
    summary = _serialize_card_summary(card, today)
    return CardDetailOut(
        **summary.model_dump(),
        rules=[_serialize_rule(r) for r in active_rules],
        expired_rules_count=expired_count,
    )


def _resolve_card(db: Session, card_id_or_slug: str) -> Card | None:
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


def _list_user_cards(db: Session, user: User) -> list[UserCardOut]:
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
                card=_serialize_card_detail(uc.card, today),
                custom_label=uc.custom_label,
                selected_category_codes=list(uc.selected_category_codes or []),
                used_cashback_rub=format_decimal_2(used),
                period_ym=period,
            )
        )
    return out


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

    return [_serialize_card_summary(c, today) for c in card_rows]


@router.get("/cards/{card_id}", response_model=CardDetailOut)
def card(card_id: str, db: Session = Depends(get_db)):
    c = _resolve_card(db, card_id)
    if not c:
        raise HTTPException(404, "card not found")
    return _serialize_card_detail(c, date.today())


@router.post("/recommendations", response_model=RecommendationOut)
def recommendations(
    payload: RecommendationRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(current_user),
):
    if payload.scope == "my_cards" and not user:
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
        raise HTTPException(404, str(exc)) from exc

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
            apply_url=x["card"].apply_url or "",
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
            apply_url=offer["card"].apply_url or "",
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
        calculated_at=datetime.utcnow(),
    )


@router.get("/my-cards", response_model=list[UserCardOut])
def my_cards(db: Session = Depends(get_db), user: User = Depends(require_user)):
    return _list_user_cards(db, user)


@router.post("/my-cards", response_model=list[UserCardOut], status_code=201)
def add_my_card(
    payload: MyCardCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    c = _resolve_card(db, payload.card_id)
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
    return _list_user_cards(db, user)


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
        card_obj = _resolve_card(db, item_id)
        if card_obj:
            row = db.scalar(
                select(UserCard).where(UserCard.user_id == user.id, UserCard.card_id == card_obj.id)
            )
    if not row:
        raise HTTPException(404, "my card not found")
    db.delete(row)
    db.commit()
    return _list_user_cards(db, user)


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
    return _list_user_cards(db, user)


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
    return _list_user_cards(db, user)


def _build_monthly_stats(db: Session, user: User) -> MonthlyStatsOut:
    period = date.today().strftime("%Y-%m")
    month_start = datetime.strptime(f"{period}-01", "%Y-%m-%d")
    rows = (
        db.scalars(
            select(PurchaseStat)
            .options(joinedload(PurchaseStat.card).joinedload(Card.bank))
            .where(PurchaseStat.user_id == user.id, PurchaseStat.created_at >= month_start)
            .order_by(PurchaseStat.created_at.desc(), PurchaseStat.id.desc())
        )
        .all()
    )
    cats = {c.code: c.name for c in db.scalars(select(Category)).all()}
    total_cashback = sum((r.cashback_rub for r in rows), Decimal("0.00"))
    total_spent = sum((r.amount_rub for r in rows), Decimal("0.00"))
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
        for r in rows[:10]
    ]
    return MonthlyStatsOut(
        period_ym=period,
        total_cashback_rub=format_decimal_2(total_cashback),
        total_spent_rub=format_decimal_2(total_spent),
        purchases_count=len(rows),
        recent_purchases=entries,
    )


@router.get("/stats", response_model=MonthlyStatsOut)
def get_stats(db: Session = Depends(get_db), user: User = Depends(require_user)):
    return _build_monthly_stats(db, user)


@router.post("/stats", response_model=MonthlyStatsOut, status_code=201)
def record_purchase(
    payload: PurchaseStatCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    c = _resolve_card(db, payload.card_id)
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
    return _build_monthly_stats(db, user)


@router.post("/session")
def create_session(response: Response, db: Session = Depends(get_db)):
    token = token_urlsafe(32)
    user = User(session_token=token)
    db.add(user)
    db.commit()
    response.set_cookie("session_token", token, httponly=True, samesite="lax")
    return {"session_token": token}
