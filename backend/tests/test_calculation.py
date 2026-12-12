from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.db import Base
from app.models import Bank, Card, CashbackRule, Category, User, UserCard, UserMonthlyLimit
from app.services.calculation import (
    _evaluate_card,
    calculate_recommendations,
    floor_rubles,
    format_decimal_2,
    format_whole_rub,
    is_rule_active_on,
)


def _make_rule(
    card: Card,
    category: Category,
    rate: str,
    *,
    limit: str | None = None,
    min_purchase: str = "0",
    valid_from: date = date(2025, 1, 1),
    valid_to: date | None = None,
    requires_monthly_selection: bool = False,
    rule_hash: str = "hash-1",
) -> CashbackRule:
    rule = CashbackRule(
        category_id=category.id,
        rate_percent=Decimal(rate),
        monthly_limit_rub=Decimal(limit) if limit is not None else None,
        min_purchase_rub=Decimal(min_purchase),
        rounding_mode="FLOOR_RUB",
        valid_from=valid_from,
        valid_to=valid_to,
        requires_monthly_selection=requires_monthly_selection,
        rule_hash=rule_hash,
    )
    rule.card = card
    rule.category = category
    card.rules.append(rule)
    return rule


def _make_card_fixture():
    bank = Bank(slug="testbank", name="Test Bank", accent_color="#059669")
    supermarkets = Category(id=1, code="SUPERMARKETS", name="Супермаркеты", is_fallback=False)
    all_purchases = Category(id=2, code="ALL_PURCHASES", name="Все покупки", is_fallback=True)
    card = Card(slug="test-card", name="Test Card", is_active=True)
    card.bank = bank
    return card, supermarkets, all_purchases


def test_floor_rubles_and_formatters():
    assert floor_rubles(Decimal("37.50")) == Decimal("37")
    assert floor_rubles(Decimal("125.99")) == Decimal("125")
    assert format_whole_rub(Decimal("99.99")) == "99"
    assert format_decimal_2(Decimal("5")) == "5.00"


def test_is_rule_active_on_boundaries():
    card, supermarkets, _ = _make_card_fixture()
    rule = _make_rule(
        card,
        supermarkets,
        "5.0",
        valid_from=date(2026, 11, 1),
        valid_to=date(2026, 12, 1),
    )
    assert is_rule_active_on(rule, date(2026, 10, 31)) is False
    assert is_rule_active_on(rule, date(2026, 11, 1)) is True
    assert is_rule_active_on(rule, date(2026, 11, 30)) is True
    assert is_rule_active_on(rule, date(2026, 12, 1)) is False


def test_evaluate_min_purchase_not_met():
    card, supermarkets, _ = _make_card_fixture()
    _make_rule(card, supermarkets, "5.0", min_purchase="1000")
    res = _evaluate_card(
        card, supermarkets, Decimal("999.99"), None, Decimal("0"), "all", date(2026, 11, 21)
    )
    assert res["reason_code"] == "MIN_PURCHASE_NOT_MET"
    assert res["cashback"] == Decimal("0")


def test_evaluate_limit_capped_exhausted_and_unlimited():
    card, supermarkets, _ = _make_card_fixture()
    _make_rule(card, supermarkets, "10.0", limit="500")
    uc = UserCard(user_id=1, card_id=1, selected_category_codes=["SUPERMARKETS"])

    capped = _evaluate_card(
        card, supermarkets, Decimal("3000"), uc, Decimal("350"), "my_cards", date(2026, 11, 21)
    )
    assert capped["reason_code"] == "LIMIT_CAPPED"
    assert capped["is_capped"] is True
    assert capped["cashback"] == Decimal("150")
    assert capped["remaining"] == Decimal("150")

    exhausted = _evaluate_card(
        card, supermarkets, Decimal("3000"), uc, Decimal("500"), "my_cards", date(2026, 11, 21)
    )
    assert exhausted["reason_code"] == "LIMIT_EXHAUSTED"
    assert exhausted["cashback"] == Decimal("0")

    card_unlim, cats_sm, _ = _make_card_fixture()
    _make_rule(card_unlim, cats_sm, "2.0", limit=None, rule_hash="hash-unlim")
    unlim = _evaluate_card(
        card_unlim, cats_sm, Decimal("10000"), uc, Decimal("9999"), "my_cards", date(2026, 11, 21)
    )
    assert unlim["reason_code"] == "OK"
    assert unlim["remaining"] is None
    assert unlim["cashback"] == Decimal("200")


def test_evaluate_fallback_and_category_selection():
    card, supermarkets, all_purchases = _make_card_fixture()
    _make_rule(
        card,
        supermarkets,
        "5.0",
        requires_monthly_selection=True,
        rule_hash="hash-direct",
    )
    _make_rule(card, all_purchases, "1.0", rule_hash="hash-fallback")
    uc = UserCard(user_id=1, card_id=1, selected_category_codes=[])

    # Direct category not selected -> falls back to ALL_PURCHASES
    fb = _evaluate_card(
        card, supermarkets, Decimal("2500"), uc, Decimal("0"), "my_cards", date(2026, 11, 21)
    )
    assert fb["reason_code"] == "FALLBACK_ALL_PURCHASES"
    assert fb["is_fallback"] is True
    assert fb["cashback"] == Decimal("25")

    # Without fallback rule and without selected category -> CATEGORY_NOT_SELECTED
    card_no_fb, sm2, _ = _make_card_fixture()
    _make_rule(card_no_fb, sm2, "5.0", requires_monthly_selection=True, rule_hash="hash-only")
    not_sel = _evaluate_card(
        card_no_fb, sm2, Decimal("2500"), uc, Decimal("0"), "my_cards", date(2026, 11, 21)
    )
    assert not_sel["reason_code"] == "CATEGORY_NOT_SELECTED"
    assert not_sel["cashback"] == Decimal("0")

    # Unsupported category with no fallback -> CATEGORY_NOT_SUPPORTED
    card_empty, sm3, _ = _make_card_fixture()
    unsupported = _evaluate_card(
        card_empty, sm3, Decimal("2500"), None, Decimal("0"), "all", date(2026, 11, 21)
    )
    assert unsupported["reason_code"] == "CATEGORY_NOT_SUPPORTED"


def test_calculate_recommendations_ranking_expired_rules_and_better_offer():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with SessionLocal() as db:
        bank = Bank(slug="b1", name="Bank One")
        sm = Category(code="SUPERMARKETS", name="Супермаркеты", is_fallback=False)
        all_cat = Category(code="ALL_PURCHASES", name="Все покупки", is_fallback=True)
        user = User(email="calc@example.com", session_token="tok-calc")
        card_user = Card(slug="user-card", name="User Card", bank=bank, is_active=True)
        card_catalog = Card(slug="catalog-card", name="Catalog Card", bank=bank, is_active=True)
        db.add_all([bank, sm, all_cat, user, card_user, card_catalog])
        db.flush()

        # Expired high-rate rule must be ignored; active 2% fallback applies instead
        _make_rule(
            card_user,
            sm,
            "15.0",
            valid_from=date(2020, 1, 1),
            valid_to=date(2020, 2, 1),
            rule_hash="expired-rule",
        )
        _make_rule(card_user, all_cat, "2.0", rule_hash="active-user-fb")
        _make_rule(card_catalog, sm, "7.0", limit="5000", rule_hash="active-cat-rule")

        uc = UserCard(user_id=user.id, card_id=card_user.id)
        db.add(uc)
        db.flush()
        db.add(
            UserMonthlyLimit(
                user_card_id=uc.id,
                period_ym=date.today().strftime("%Y-%m"),
                used_cashback_rub=Decimal("0"),
            )
        )
        db.commit()

        results, better = calculate_recommendations(
            db, "SUPERMARKETS", Decimal("1000"), scope="my_cards", user_id=user.id
        )
        assert len(results) == 1
        assert results[0]["cashback"] == Decimal("20")
        assert results[0]["reason_code"] == "FALLBACK_ALL_PURCHASES"
        assert better is not None
        assert better["card"].slug == "catalog-card"
        assert better["cashback"] == Decimal("70")
        assert better["delta"] == Decimal("50")

        all_results, better_all = calculate_recommendations(
            db, "SUPERMARKETS", Decimal("1000"), scope="all", user_id=user.id
        )
        assert [r["card"].slug for r in all_results] == ["catalog-card", "user-card"]
        assert better_all is None

        with pytest.raises(ValueError, match="CATEGORY_NOT_FOUND"):
            calculate_recommendations(db, "UNKNOWN", Decimal("1000"))
