import sys
from datetime import date, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from sqlalchemy import select

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.db import SessionLocal
from app.models import Bank, Card, CashbackRule, Category


def make_rule_hash(card_slug: str, category_code: str, valid_from: date) -> str:
    return sha256(f"{card_slug}|{category_code}|{valid_from.isoformat()}".encode()).hexdigest()


BANKS = [
    {"slug": "t-bank", "name": "Т-Банк", "accent_color": "#f5c518"},
    {"slug": "alfa", "name": "Альфа-Банк", "accent_color": "#ef3124"},
    {"slug": "sber", "name": "СберБанк", "accent_color": "#21a038"},
    {"slug": "vtb", "name": "ВТБ", "accent_color": "#009fdf"},
    {"slug": "ozon", "name": "Ozon Банк", "accent_color": "#005bff"},
    {"slug": "yandex", "name": "Яндекс Банк", "accent_color": "#fc3f1d"},
    {"slug": "wb", "name": "WB Банк", "accent_color": "#cb11ab"},
    {"slug": "gazprombank", "name": "Газпромбанк", "accent_color": "#1e3a8a"},
    {"slug": "mts", "name": "МТС Банк", "accent_color": "#e30611"},
    {"slug": "raiffeisen", "name": "Райффайзенбанк", "accent_color": "#fee600"},
    {"slug": "sovcombank", "name": "Совкомбанк", "accent_color": "#2563eb"},
]

CATEGORIES = [
    {"code": "SUPERMARKETS", "name": "Супермаркеты", "icon": "shopping-cart", "is_fallback": False},
    {"code": "CAFE", "name": "Кафе и рестораны", "icon": "utensils", "is_fallback": False},
    {"code": "TAXI", "name": "Такси и транспорт", "icon": "car", "is_fallback": False},
    {"code": "FUEL", "name": "АЗС и топливо", "icon": "fuel", "is_fallback": False},
    {"code": "PHARMACY", "name": "Аптеки", "icon": "pill", "is_fallback": False},
    {"code": "MARKETPLACES", "name": "Маркетплейсы", "icon": "shopping-cart", "is_fallback": False},
    {"code": "ELECTRONICS", "name": "Электроника", "icon": "cpu", "is_fallback": False},
    {"code": "CLOTHING", "name": "Одежда и обувь", "icon": "shirt", "is_fallback": False},
    {"code": "TRAVEL", "name": "Путешествия", "icon": "plane", "is_fallback": False},
    {"code": "ALL_PURCHASES", "name": "Все покупки", "icon": "sparkles", "is_fallback": True},
]

CARDS = [
    {
        "slug": "apelsinovaya-x5",
        "name": "Апельсиновая карта (X5)",
        "bank_slug": "alfa",
        "apply_url": "https://alfabank.ru/everyday/debit-cards/apelsinovaya/",
        "requires_category_selection": True,
        "max_selected_categories": 3,
        "reward_label": "Баллы «Апельсинки» (10 = 1 ₽)",
        "is_cash_rub": False,
        "highlights": "7% в Пятёрочке и Перекрёстке (до 11% с «Пакетом») + 3 категории на выбор.",
        "caveats": [
            "7% действует только на товары без жёлтых/акционных ценников в Пятёрочке и Перекрёстке",
            "Минимальный чек — от 100 ₽, сумма для расчёта округляется кратно 100 ₽",
            "Общий лимит: 50 000 баллов (5 000 ₽) в месяц; баллы списываются до 100% чека в X5",
        ],
    },
    {
        "slug": "ozon-karta",
        "name": "Ozon Карта",
        "bank_slug": "ozon",
        "apply_url": "https://finance.ozon.ru/",
        "requires_category_selection": True,
        "max_selected_categories": 4,
        "reward_label": "Рубли",
        "is_cash_rub": True,
        "highlights": "4 категории до 25% вне Ozon + 1% на всё, скидка до 30% на самом Ozon.",
        "caveats": [
            "На самом Ozon кэшбэк рублями не начисляется — вместо него действует «спеццена по Ozon Карте»",
            "Лимит: до 1 500 ₽ в рамках одной повышенной категории и до 3 000 ₽ суммарно в месяц",
            "С подпиской Ozon Premium можно выбрать 5 категорий вместо 4",
        ],
    },
    {
        "slug": "tbank-black",
        "name": "T-Bank Black",
        "bank_slug": "t-bank",
        "apply_url": "https://www.tbank.ru/cards/debit-cards/tinkoff-black/",
        "requires_category_selection": True,
        "max_selected_categories": 4,
        "reward_label": "Рубли",
        "is_cash_rub": True,
        "highlights": "4 категории на выбор до 15% + партнёрские предложения и 1% на всё.",
        "caveats": [
            "Базовый лимит кэшбэка — 3 000 ₽/мес (5 000 ₽ с T-Bank Pro, 30 000 ₽ с Premium)",
            "Выплата реальными рублями на счёт в расчётную дату",
            "Округление кэшбэка вниз до целого рубля с каждой покупки от 100 ₽",
        ],
    },
    {
        "slug": "alfa-karta",
        "name": "Альфа-Карта",
        "bank_slug": "alfa",
        "apply_url": "https://alfabank.ru/everyday/debit-cards/alfacard/",
        "requires_category_selection": True,
        "max_selected_categories": 3,
        "reward_label": "Рубли",
        "is_cash_rub": True,
        "highlights": "3 категории до 5–30% + Барабан суперкэшбэка, лимит 5 000 ₽/мес.",
        "caveats": [
            "С подпиской Альфа-Смарт доступно 4 категории вместо 3",
            "Стандартный лимит — 5 000 ₽/мес (15 000 ₽ с Alfa Only)",
            "Округление кэшбэка вниз до целого рубля с каждой покупки",
        ],
    },
    {
        "slug": "yandex-pay",
        "name": "Карта Пэй (Яндекс)",
        "bank_slug": "yandex",
        "apply_url": "https://bank.yandex.ru/pay",
        "requires_category_selection": True,
        "max_selected_categories": 5,
        "reward_label": "Баллы Плюса (1 = 1 ₽)",
        "is_cash_rub": False,
        "highlights": "До 5 категорий в месяц (Такси, Кафе, Маркетплейсы, Одежда) + до 25% по СБП-акциям.",
        "caveats": [
            "Для начисления и списания баллов нужна активная подписка Яндекс Плюс",
            "Баллы не выводятся на счёт, но списываются 1:1 в Яндекс Такси, Маркете, Еде и Лавке",
            "Средний базовый лимит — 2 000–10 000 баллов в месяц в зависимости от уровня/опций",
        ],
    },
    {
        "slug": "sberkarta",
        "name": "СберКарта",
        "bank_slug": "sber",
        "apply_url": "https://www.sberbank.ru/ru/person/bank_cards/debit/sberkarta",
        "requires_category_selection": True,
        "max_selected_categories": 3,
        "reward_label": "СберСпасибо",
        "is_cash_rub": False,
        "highlights": "До 3 категорий до 5–10% + повышенные начисления у партнёров экосистемы Сбера.",
        "caveats": [
            "Начисляются бонусы «СберСпасибо» (1:1 у партнёров; обмен в рубли ~0,5 ₽ за бонус)",
            "Базовый лимит — 2 000–3 000 бонусов/мес (выше со СберПрайм)",
            "Набор категорий и лимиты зависят от уровня в программе лояльности",
        ],
    },
    {
        "slug": "vtb-karta",
        "name": "Дебетовая карта ВТБ",
        "bank_slug": "vtb",
        "apply_url": "https://www.vtb.ru/personal/karty/debetovye/karta-dlya-zhizni/",
        "requires_category_selection": True,
        "max_selected_categories": 3,
        "reward_label": "Рубли",
        "is_cash_rub": True,
        "highlights": "3 категории на выбор до 15% (до 5–8 с остатками) и выплата рублями.",
        "caveats": [
            "Базовый лимит — 3 000 ₽/мес (30 000 ₽ с пакетом «Привилегия»)",
            "Дополнительные категории открываются при поддержании остатков на счетах («Расти с ВТБ»)",
        ],
    },
    {
        "slug": "wb-bank-card",
        "name": "Карта WB Банка",
        "bank_slug": "wb",
        "apply_url": "https://www.wildberries.ru/",
        "requires_category_selection": True,
        "max_selected_categories": 4,
        "reward_label": "Баллы «Ягодки» (на WB)",
        "is_cash_rub": False,
        "highlights": "До 4 категорий до 10% при оплате картой, стикером или по QR вне Wildberries.",
        "caveats": [
            "Начисляются баллы «Ягодки» (1 балл = 1 ₽ скидки только на Wildberries)",
            "Вывести баллы деньгами на счёт нельзя; срок жизни баллов — до 1 года",
            "Месячный лимит — 3 000 баллов",
        ],
    },
    {
        "slug": "gazprom-umnaya",
        "name": "Умная карта «Мир»",
        "bank_slug": "gazprombank",
        "apply_url": "https://www.gazprombank.ru/personal/cards/",
        "requires_category_selection": True,
        "max_selected_categories": 5,
        "reward_label": "Баллы (компенсация 1:1)",
        "is_cash_rub": False,
        "highlights": "5 категорий (до 6–7 с подпиской) со ставкой 1%–6% от среднемесячного остатка.",
        "caveats": [
            "При среднемесячном остатке < 10 000 ₽ кэшбэк не начисляется (1% от 10k, 3% от 30k, 4% от 60k, 6% от 120k ₽)",
            "В расчёте показана ставка 4% (ориентир для остатка от 60 000 ₽)",
            "Лимит без подписки — 5 000 баллов/мес (до 10 000 при остатке от 120 000 ₽)",
        ],
    },
    {
        "slug": "mts-dengi",
        "name": "МТС Деньги",
        "bank_slug": "mts",
        "apply_url": "https://www.mtsbank.ru/chastnim-licam/karti/mts-dengi/",
        "requires_category_selection": True,
        "max_selected_categories": 5,
        "reward_label": "МТС Cashback (баллы)",
        "is_cash_rub": False,
        "highlights": "5 категорий на выбор до 5–25% + высокий месячный лимит 10 000 баллов.",
        "caveats": [
            "Баллами можно компенсировать покупки по карте, оплачивать связь МТС и каршеринг",
            "Максимальный суммарный лимит — 10 000 баллов в месяц",
        ],
    },
    {
        "slug": "raiffeisen-cashback",
        "name": "Кэшбэк-карта",
        "bank_slug": "raiffeisen",
        "apply_url": "https://www.raiffeisen.ru/retail/cards/debit/cashback-card/",
        "requires_category_selection": False,
        "max_selected_categories": 0,
        "reward_label": "Рубли",
        "is_cash_rub": True,
        "highlights": "Фиксированные 1,5% рублями на все покупки без выбора категорий и без лимита.",
        "caveats": [
            "Максимальная сумма кэшбэка в месяц не ограничена",
            "Не начисляется за переводы, ЖКХ, мобильную связь, штрафы и оплату по QR-коду СБП",
        ],
    },
    {
        "slug": "sovcom-halva",
        "name": "Халва (своими средствами)",
        "bank_slug": "sovcombank",
        "apply_url": "https://halvacard.ru/",
        "requires_category_selection": False,
        "max_selected_categories": 0,
        "reward_label": "Баллы (1 = 1 ₽)",
        "is_cash_rub": False,
        "highlights": "До 5–10% у партнёров при оплате Pay/онлайн и чеке от 10 000 ₽; 1–2% вне сети.",
        "caveats": [
            "Без подписки «Халва.Десятка» лимит 3 000 баллов/мес (с подпиской — 5 000 баллов и удвоенные ставки)",
            "Повышенная ставка 5–10% действует только в магазинах-партнёрах при оплате телефоном/онлайн",
        ],
    },
]


def seed() -> None:
    today = date.today()
    month_start = today.replace(day=1)
    next_month_start = (month_start + timedelta(days=32)).replace(day=1)
    prev_month_start = (month_start - timedelta(days=1)).replace(day=1)
    year_start = date(today.year, 1, 1)

    rules_spec = [
        # 1. Апельсиновая карта
        ("apelsinovaya-x5", "SUPERMARKETS", "7.00", "5000.00", "100.00", month_start, next_month_start, False),
        ("apelsinovaya-x5", "CAFE", "5.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("apelsinovaya-x5", "PHARMACY", "5.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("apelsinovaya-x5", "FUEL", "5.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("apelsinovaya-x5", "ALL_PURCHASES", "1.00", "5000.00", "100.00", year_start, None, False),
        # 2. Ozon Карта
        ("ozon-karta", "CAFE", "5.00", "1500.00", "100.00", month_start, next_month_start, True),
        ("ozon-karta", "CLOTHING", "5.00", "1500.00", "100.00", month_start, next_month_start, True),
        ("ozon-karta", "ELECTRONICS", "5.00", "1500.00", "100.00", month_start, next_month_start, True),
        ("ozon-karta", "SUPERMARKETS", "5.00", "1500.00", "100.00", month_start, next_month_start, True),
        ("ozon-karta", "TAXI", "5.00", "1500.00", "100.00", month_start, next_month_start, True),
        ("ozon-karta", "ALL_PURCHASES", "1.00", "3000.00", "100.00", year_start, None, False),
        # 3. T-Bank Black (+ archived SCD Type 2 rule)
        ("tbank-black", "SUPERMARKETS", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("tbank-black", "CAFE", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("tbank-black", "TAXI", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("tbank-black", "PHARMACY", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("tbank-black", "TRAVEL", "7.00", "3000.00", "500.00", month_start, next_month_start, False),
        ("tbank-black", "ALL_PURCHASES", "1.00", "3000.00", "100.00", year_start, None, False),
        ("tbank-black", "SUPERMARKETS", "10.00", "3000.00", "100.00", prev_month_start, month_start, True),
        # 4. Альфа-Карта
        ("alfa-karta", "SUPERMARKETS", "5.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("alfa-karta", "CLOTHING", "5.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("alfa-karta", "FUEL", "5.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("alfa-karta", "ELECTRONICS", "5.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("alfa-karta", "ALL_PURCHASES", "1.00", "5000.00", "100.00", year_start, None, False),
        # 5. Карта Пэй (Яндекс)
        ("yandex-pay", "TAXI", "10.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("yandex-pay", "MARKETPLACES", "5.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("yandex-pay", "CAFE", "5.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("yandex-pay", "SUPERMARKETS", "3.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("yandex-pay", "TRAVEL", "5.00", "5000.00", "500.00", month_start, next_month_start, True),
        ("yandex-pay", "ALL_PURCHASES", "1.00", "5000.00", "100.00", year_start, None, False),
        # 6. СберКарта
        ("sberkarta", "CAFE", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("sberkarta", "FUEL", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("sberkarta", "PHARMACY", "3.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("sberkarta", "SUPERMARKETS", "3.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("sberkarta", "ALL_PURCHASES", "1.00", "3000.00", "100.00", year_start, None, False),
        # 7. Дебетовая карта ВТБ
        ("vtb-karta", "FUEL", "7.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("vtb-karta", "TAXI", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("vtb-karta", "SUPERMARKETS", "3.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("vtb-karta", "PHARMACY", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("vtb-karta", "ALL_PURCHASES", "1.00", "3000.00", "100.00", year_start, None, False),
        # 8. Карта WB Банка
        ("wb-bank-card", "CLOTHING", "7.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("wb-bank-card", "SUPERMARKETS", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("wb-bank-card", "CAFE", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("wb-bank-card", "TAXI", "5.00", "3000.00", "100.00", month_start, next_month_start, True),
        ("wb-bank-card", "ALL_PURCHASES", "1.00", "3000.00", "100.00", year_start, None, False),
        # 9. Газпромбанк Умная карта
        ("gazprom-umnaya", "SUPERMARKETS", "4.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("gazprom-umnaya", "MARKETPLACES", "4.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("gazprom-umnaya", "CAFE", "4.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("gazprom-umnaya", "FUEL", "4.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("gazprom-umnaya", "TAXI", "4.00", "5000.00", "100.00", month_start, next_month_start, True),
        ("gazprom-umnaya", "ALL_PURCHASES", "1.00", "5000.00", "100.00", year_start, None, False),
        # 10. МТС Деньги
        ("mts-dengi", "SUPERMARKETS", "5.00", "10000.00", "100.00", month_start, next_month_start, True),
        ("mts-dengi", "FUEL", "5.00", "10000.00", "100.00", month_start, next_month_start, True),
        ("mts-dengi", "ELECTRONICS", "5.00", "10000.00", "500.00", month_start, next_month_start, True),
        ("mts-dengi", "CAFE", "5.00", "10000.00", "100.00", month_start, next_month_start, True),
        ("mts-dengi", "TAXI", "5.00", "10000.00", "100.00", month_start, next_month_start, True),
        ("mts-dengi", "ALL_PURCHASES", "1.00", "10000.00", "100.00", year_start, None, False),
        # 11. Райффайзенбанк Кэшбэк-карта
        ("raiffeisen-cashback", "ALL_PURCHASES", "1.50", None, "0.00", year_start, None, False),
        # 12. Совкомбанк Халва
        ("sovcom-halva", "ELECTRONICS", "5.00", "3000.00", "10000.00", month_start, next_month_start, False),
        ("sovcom-halva", "CLOTHING", "5.00", "3000.00", "10000.00", month_start, next_month_start, False),
        ("sovcom-halva", "TAXI", "5.00", "3000.00", "100.00", month_start, next_month_start, False),
        ("sovcom-halva", "ALL_PURCHASES", "1.00", "3000.00", "0.00", year_start, None, False),
    ]

    with SessionLocal() as db:
        bank_rows: dict[str, Bank] = {}
        for b in BANKS:
            row = db.scalar(select(Bank).where(Bank.slug == b["slug"]))
            if row is None:
                row = Bank(**b)
                db.add(row)
            else:
                row.name = b["name"]
                row.accent_color = b["accent_color"]
            bank_rows[b["slug"]] = row
        db.flush()

        cat_rows: dict[str, Category] = {}
        for c in CATEGORIES:
            row = db.scalar(select(Category).where(Category.code == c["code"]))
            if row is None:
                row = Category(**c)
                db.add(row)
            else:
                row.name = c["name"]
                row.icon = c["icon"]
                row.is_fallback = c["is_fallback"]
            cat_rows[c["code"]] = row
        db.flush()

        card_rows: dict[str, Card] = {}
        for spec in CARDS:
            bank_slug = spec["bank_slug"]
            row = db.scalar(select(Card).where(Card.slug == spec["slug"]))
            if row is None:
                row = Card(
                    slug=spec["slug"],
                    name=spec["name"],
                    bank_id=bank_rows[bank_slug].id,
                    apply_url=spec["apply_url"],
                    is_active=True,
                    requires_category_selection=spec["requires_category_selection"],
                    max_selected_categories=spec["max_selected_categories"],
                    reward_label=spec["reward_label"],
                    is_cash_rub=spec["is_cash_rub"],
                    highlights=spec["highlights"],
                    caveats=spec["caveats"],
                )
                db.add(row)
            else:
                row.name = spec["name"]
                row.bank_id = bank_rows[bank_slug].id
                row.apply_url = spec["apply_url"]
                row.requires_category_selection = spec["requires_category_selection"]
                row.max_selected_categories = spec["max_selected_categories"]
                row.reward_label = spec["reward_label"]
                row.is_cash_rub = spec["is_cash_rub"]
                row.highlights = spec["highlights"]
                row.caveats = spec["caveats"]
            card_rows[spec["slug"]] = row
        db.flush()

        for card_slug, cat_code, rate, limit_rub, min_rub, v_from, v_to, req_sel in rules_spec:
            card_obj = card_rows[card_slug]
            cat_obj = cat_rows[cat_code]
            r_hash = make_rule_hash(card_slug, cat_code, v_from)
            existing = db.scalar(
                select(CashbackRule).where(
                    CashbackRule.card_id == card_obj.id,
                    CashbackRule.category_id == cat_obj.id,
                    CashbackRule.valid_from == v_from,
                )
            )
            if existing is None:
                db.add(
                    CashbackRule(
                        card_id=card_obj.id,
                        category_id=cat_obj.id,
                        rate_percent=Decimal(rate),
                        monthly_limit_rub=Decimal(limit_rub) if limit_rub is not None else None,
                        min_purchase_rub=Decimal(min_rub),
                        rounding_mode="FLOOR_RUB",
                        valid_from=v_from,
                        valid_to=v_to,
                        requires_monthly_selection=req_sel,
                        rule_hash=r_hash,
                    )
                )

        db.commit()


if __name__ == "__main__":
    seed()
    print("Database seeded successfully.")
