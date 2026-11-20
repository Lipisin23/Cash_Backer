from datetime import date
from decimal import Decimal
from hashlib import sha256

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Bank, Card, CashbackRule, Category


def rule_hash(card: str, category: str, rate: str) -> str:
    return sha256(f"{card}|{category}|{rate}|0|0|{date.today()}".encode()).hexdigest()


with SessionLocal() as db:
    banks = {"tbank": Bank(slug="tbank", name="Т-Банк"), "alpha": Bank(slug="alpha", name="Альфа-Банк")}
    for bank in banks.values():
        if not db.scalar(select(Bank).where(Bank.slug == bank.slug)): db.add(bank)
    categories = {"SUPERMARKETS": "Супермаркеты", "CAFE": "Кафе", "ALL_PURCHASES": "Все покупки"}
    category_rows = {}
    for code, name in categories.items():
        row = db.scalar(select(Category).where(Category.code == code)) or Category(code=code, name=name, is_fallback=code == "ALL_PURCHASES")
        db.add(row); category_rows[code] = row
    db.flush()
    cards = [("tbank-black", "Т-Банк Black", banks["tbank"], "5.00", "SUPERMARKETS"), ("alpha-1", "Альфа-Карта", banks["alpha"], "3.00", "ALL_PURCHASES")]
    for slug, name, bank, rate, category in cards:
        card = db.scalar(select(Card).where(Card.slug == slug)) or Card(slug=slug, name=name, bank_id=bank.id, apply_url="https://example.com/apply")
        db.add(card); db.flush()
        if not db.scalar(select(CashbackRule).where(CashbackRule.card_id == card.id, CashbackRule.category_id == category_rows[category].id)):
            db.add(CashbackRule(card_id=card.id, category_id=category_rows[category].id, rate_percent=Decimal(rate), monthly_limit_rub=Decimal("3000"), min_purchase_rub=Decimal("0"), rounding_mode="FLOOR_RUB", valid_from=date.today(), rule_hash=rule_hash(slug, category, rate)))
    db.commit()
