from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ErrorOut(BaseModel):
    detail: str = Field(
        description="Описание ошибки",
        examples=["session required"],
    )


class HealthDatabaseCheckOut(BaseModel):
    status: Literal["ok", "error"] = Field(
        description="Состояние подключения к базе данных",
        examples=["ok"],
    )
    latency_ms: float | None = Field(
        default=None,
        description="Задержка выполнения SELECT 1 в миллисекундах (присутствует при status='ok')",
        examples=[0.84],
    )


class HealthChecksOut(BaseModel):
    database: HealthDatabaseCheckOut = Field(description="Проверка базы данных")


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"] = Field(
        description="Общий статус готовности сервиса",
        examples=["ok"],
    )
    version: str = Field(
        description="Версия API сервиса",
        examples=["0.1.0"],
    )
    checks: HealthChecksOut = Field(description="Детальные проверки зависимостей")


class BankOut(BaseModel):
    id: str = Field(description="Идентификатор банка", examples=["1"])
    slug: str = Field(description="Уникальный slug банка", examples=["t-bank"])
    name: str = Field(description="Название банка", examples=["Т-Банк"])
    accent_color: str = Field(description="Фирменный HEX-цвет банка", examples=["#f5c518"])


class CategoryOut(BaseModel):
    id: str = Field(description="Идентификатор категории", examples=["1"])
    code: str = Field(description="Системный код категории", examples=["SUPERMARKETS"])
    name: str = Field(description="Отображаемое название категории", examples=["Супермаркеты"])
    icon: str = Field(description="Имя иконки на фронтенде", examples=["shopping-cart"])
    is_fallback: bool = Field(
        description="Признак базовой категории «Все покупки» (fallback)",
        examples=[False],
    )


class CashbackRuleOut(BaseModel):
    id: str = Field(description="Идентификатор правила кэшбэка", examples=["12"])
    card_id: str = Field(description="Идентификатор карты", examples=["2"])
    category_code: str = Field(description="Код категории покупки", examples=["SUPERMARKETS"])
    category_name: str = Field(description="Название категории", examples=["Супермаркеты"])
    rate_percent: str = Field(
        description="Ставка кэшбэка в процентах (формат с 2 знаками после запятой)",
        examples=["5.00"],
    )
    monthly_limit_rub: str | None = Field(
        description="Месячный лимит кэшбэка в рублях или null, если лимит не ограничен",
        examples=["3000.00"],
    )
    min_purchase_rub: str = Field(
        description="Минимальная сумма одной покупки для начисления кэшбэка",
        examples=["100.00"],
    )
    rounding_mode: str = Field(
        description="Режим округления кэшбэка",
        examples=["FLOOR_RUB"],
    )
    valid_from: date = Field(description="Дата начала действия правила", examples=["2026-01-01"])
    valid_to: date | None = Field(
        description="Дата окончания действия правила (не включительно) или null для бессрочного",
        examples=[None],
    )
    requires_monthly_selection: bool = Field(
        description="Требуется ли ежемесячный выбор категории в приложении банка",
        examples=[True],
    )
    rule_hash: str = Field(
        description="SHA-256 хэш правила для версионирования",
        examples=["9a3c1f..."],
    )


class TopCategoryOut(BaseModel):
    category_code: str = Field(description="Код категории", examples=["SUPERMARKETS"])
    category_name: str = Field(description="Название категории", examples=["Супермаркеты"])
    rate_percent: str = Field(description="Максимальная ставка в категории (%)", examples=["7.00"])


class CardSummaryOut(BaseModel):
    id: str = Field(description="Идентификатор карты", examples=["1"])
    slug: str = Field(description="Уникальный slug карты", examples=["apelsinovaya-x5"])
    name: str = Field(description="Название карты", examples=["Апельсиновая карта (X5)"])
    bank: BankOut = Field(description="Информация о банке-эмитенте")
    apply_url: str = Field(
        description="Ссылка на страницу оформления карты на сайте банка",
        examples=["https://alfabank.ru/everyday/debit-cards/apelsin/"],
    )
    is_active: bool = Field(description="Активна ли карта в каталоге", examples=[True])
    requires_category_selection: bool = Field(
        description="Требует ли карта выбора любимых категорий на месяц",
        examples=[True],
    )
    max_selected_categories: int = Field(
        description="Максимум выбираемых категорий на месяц",
        examples=[3],
    )
    reward_label: str = Field(
        description="Тип начисления вознаграждения (рубли, баллы и т.п.)",
        examples=["Баллы «Апельсинки» (10 = 1 ₽)"],
    )
    is_cash_rub: bool = Field(
        description="True, если кэшбэк начисляется чистыми рублями",
        examples=[False],
    )
    highlights: str = Field(
        description="Краткое описание ключевых преимуществ карты",
        examples=["7% в Пятёрочке и Перекрёстке + 3 категории на выбор."],
    )
    caveats: list[str] = Field(
        description="Важные ограничения и сноски по условиям карты",
        examples=[["Минимальный чек - от 100 ₽"]],
    )
    top_categories: list[TopCategoryOut] = Field(
        description="До 3 активных категорий с наибольшей ставкой",
    )


class CardDetailOut(CardSummaryOut):
    rules: list[CashbackRuleOut] = Field(description="Список актуальных на сегодня правил кэшбэка")
    expired_rules_count: int = Field(
        description="Количество скрытых истёкших/будущих правил карты",
        examples=[0],
    )


class RecommendationRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "category_code": "SUPERMARKETS",
                    "amount_rub": "2500.00",
                    "scope": "all",
                },
                {
                    "category_code": "FUEL",
                    "amount_rub": "3200",
                    "scope": "my_cards",
                },
            ]
        }
    )

    category_code: str = Field(
        min_length=1,
        max_length=80,
        description="Код категории покупки (из GET /api/v1/categories)",
        examples=["SUPERMARKETS"],
    )
    amount_rub: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
        description="Сумма покупки в рублях (> 0, до 2 знаков после запятой)",
        examples=["2500.00"],
    )
    scope: Literal["all", "my_cards"] = Field(
        default="all",
        description="Область поиска: 'all' — весь каталог, 'my_cards' — только карты пользователя (требует сессию)",
        examples=["all"],
    )


class RecommendationQueryOut(BaseModel):
    category: str = Field(description="Запрошенный код категории", examples=["SUPERMARKETS"])
    amount_rub: str = Field(description="Сумма покупки (2 знака после запятой)", examples=["2500.00"])
    scope: Literal["all", "my_cards"] = Field(description="Режим расчёта", examples=["all"])


class RecommendationItem(BaseModel):
    rank: int = Field(description="Место в рейтинге (начиная с 1)", examples=[1])
    card_id: str = Field(description="Идентификатор карты", examples=["1"])
    card_slug: str = Field(description="Slug карты", examples=["apelsinovaya-x5"])
    card_name: str = Field(description="Название карты", examples=["Апельсиновая карта (X5)"])
    bank_name: str = Field(description="Название банка", examples=["Альфа-Банк"])
    bank_slug: str = Field(description="Slug банка", examples=["alfa"])
    bank_accent: str = Field(description="HEX-цвет банка", examples=["#ef3124"])
    reward_label: str = Field(description="Тип вознаграждения", examples=["Рубли"])
    is_cash_rub: bool = Field(description="Признак выплаты кэшбэка рублями", examples=[True])
    cashback_rub: str = Field(
        description="Итоговый кэшбэк в целых рублях (округление вниз FLOOR_RUB)",
        examples=["175"],
    )
    applied_rate_percent: str = Field(description="Применённая ставка (%)", examples=["7.00"])
    is_fallback_rate: bool = Field(
        description="True, если применена базовая ставка «Все покупки»",
        examples=[False],
    )
    is_limit_capped: bool = Field(
        description="True, если сумма кэшбэка урезана остатком месячного лимита",
        examples=[False],
    )
    is_user_card: bool = Field(
        description="True, если карта добавлена в кошелёк пользователя",
        examples=[True],
    )
    remaining_limit_rub: str | None = Field(
        description="Оставшийся месячный лимит кэшбэка (₽) или null при отсутствии лимита",
        examples=["2825.00"],
    )
    monthly_limit_rub: str | None = Field(
        description="Месячный лимит кэшбэка (₽) или null при отсутствии лимита",
        examples=["3000.00"],
    )
    valid_until: date | None = Field(
        description="Дата окончания действия применённого правила или null",
        examples=[None],
    )
    explanation: str = Field(
        description="Человекочитаемое пояснение расчёта",
        examples=["Начислится 175 ₽ в категории «Супермаркеты»"],
    )
    reason_code: str = Field(
        description=(
            "Машиночитаемый код результата: OK, FALLBACK_ALL_PURCHASES, LIMIT_CAPPED, "
            "LIMIT_EXHAUSTED, MIN_PURCHASE_NOT_MET, CATEGORY_NOT_SELECTED, CATEGORY_NOT_SUPPORTED"
        ),
        examples=["OK"],
    )
    apply_url: str = Field(
        description="Ссылка на оформление карты",
        examples=["https://alfabank.ru/everyday/debit-cards/apelsin/"],
    )


class BetterCatalogOfferOut(BaseModel):
    card_id: str = Field(description="Идентификатор более выгодной карты из каталога", examples=["2"])
    card_name: str = Field(description="Название карты", examples=["T-Bank Black"])
    bank_name: str = Field(description="Название банка", examples=["Т-Банк"])
    cashback_rub: str = Field(description="Ожидаемый кэшбэк по этой карте (₽)", examples=["250"])
    delta_rub: str = Field(description="Дополнительная выгода по сравнению с лучшей картой пользователя (₽)", examples=["75"])
    applied_rate_percent: str = Field(description="Ставка кэшбэка (%)", examples=["10.00"])
    apply_url: str = Field(description="Ссылка на оформление карты", examples=["https://www.tbank.ru/cards/debit-cards/tinkoff-black/"])


class RecommendationOut(BaseModel):
    query: RecommendationQueryOut = Field(description="Параметры выполненного расчёта")
    top_3: list[RecommendationItem] = Field(description="Топ-3 наиболее выгодных карт")
    all_results: list[RecommendationItem] = Field(description="Полный отсортированный список карт")
    better_catalog_offer: BetterCatalogOfferOut | None = Field(
        default=None,
        description="Предложение лучшей карты из каталога (заполняется в режиме scope='my_cards', если есть более выгодная карта вне кошелька)",
    )
    applied_rounding: str = Field(
        default="FLOOR_RUB",
        description="Использованный режим округления",
        examples=["FLOOR_RUB"],
    )
    calculated_at: datetime = Field(description="Временная метка расчёта (UTC)")


class MyCardCreate(BaseModel):
    card_id: str = Field(
        min_length=1,
        max_length=80,
        description="Числовой ID или slug карты из каталога",
        examples=["tbank-black"],
    )
    custom_label: str | None = Field(
        default=None,
        max_length=200,
        description="Пользовательское название карты (опционально)",
        examples=["Зарплатная Т-Банк"],
    )
    selected_category_codes: list[str] = Field(
        default_factory=list,
        max_length=20,
        description="Список кодов выбранных на месяц повышенных категорий",
        examples=[["SUPERMARKETS", "CAFE"]],
    )


class MyCardCategoriesPatch(BaseModel):
    selected_category_codes: list[str] = Field(
        default_factory=list,
        max_length=20,
        description="Новый список кодов выбранных категорий (в пределах max_selected_categories карты)",
        examples=[["SUPERMARKETS", "TAXI"]],
    )


class LimitPatch(BaseModel):
    used_cashback_rub: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=2,
        description="Уже накопленный кэшбэк за текущий месяц в рублях (>= 0)",
        examples=["1250.00"],
    )


class UserCardOut(BaseModel):
    id: str = Field(description="Идентификатор записи карты в кошельке пользователя", examples=["15"])
    card_id: str = Field(description="Идентификатор карты в каталоге", examples=["2"])
    card: CardDetailOut = Field(description="Подробная информация о карте и актуальных правилах")
    custom_label: str | None = Field(description="Пользовательская метка карты", examples=["Основная"])
    selected_category_codes: list[str] = Field(
        description="Выбранные на текущий месяц категории",
        examples=[["SUPERMARKETS", "CAFE"]],
    )
    used_cashback_rub: str = Field(
        description="Использованный за текущий месяц кэшбэк по карте (₽)",
        examples=["350.00"],
    )
    period_ym: str = Field(description="Расчётный месяц в формате YYYY-MM", examples=["2026-11"])


class PurchaseStatCreate(BaseModel):
    card_id: str = Field(
        min_length=1,
        max_length=80,
        description="Числовой ID или slug карты",
        examples=["tbank-black"],
    )
    category_code: str = Field(
        min_length=1,
        max_length=80,
        description="Код категории покупки",
        examples=["SUPERMARKETS"],
    )
    amount_rub: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
        description="Сумма покупки в рублях (> 0)",
        examples=["2000.00"],
    )
    cashback_rub: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2,
        description="Опциональное поле клиента (игнорируется — сервер пересчитывает кэшбэк по правилам карты)",
        examples=[None],
    )


class PurchaseStatEntryOut(BaseModel):
    id: str = Field(description="Идентификатор записи о покупке", examples=["42"])
    card_id: str = Field(description="Идентификатор карты", examples=["2"])
    card_name: str = Field(description="Название карты", examples=["T-Bank Black"])
    bank_name: str = Field(description="Название банка", examples=["Т-Банк"])
    category_code: str = Field(description="Код категории", examples=["SUPERMARKETS"])
    category_name: str = Field(description="Название категории", examples=["Супермаркеты"])
    amount_rub: str = Field(description="Сумма покупки (₽)", examples=["2000.00"])
    cashback_rub: str = Field(description="Начисленный кэшбэк (₽)", examples=["140.00"])
    created_at: datetime = Field(description="Дата и время фиксации покупки (UTC)")


class MonthlyStatsOut(BaseModel):
    period_ym: str = Field(description="Месяц статистики в формате YYYY-MM", examples=["2026-11"])
    total_cashback_rub: str = Field(description="Суммарный кэшбэк за месяц (₽)", examples=["420.00"])
    total_spent_rub: str = Field(description="Суммарные траты за месяц (₽)", examples=["8500.00"])
    purchases_count: int = Field(description="Количество зафиксированных покупок за месяц", examples=[4])
    recent_purchases: list[PurchaseStatEntryOut] = Field(description="Список последних покупок за месяц")


class RegisterRequest(BaseModel):
    email: EmailStr = Field(
        max_length=320,
        description="Email пользователя",
        examples=["user@example.com"],
    )
    password: str = Field(
        min_length=8,
        max_length=128,
        description="Пароль (минимум 8 символов, не из списка слабых, не совпадает с email и не только цифры)",
        examples=["StrongPass123!"],
    )


class LoginRequest(BaseModel):
    email: EmailStr = Field(
        max_length=320,
        description="Email пользователя",
        examples=["user@example.com"],
    )
    password: str = Field(
        min_length=1,
        max_length=128,
        description="Пароль от аккаунта",
        examples=["StrongPass123!"],
    )


class DeleteAccountRequest(BaseModel):
    password: str = Field(
        min_length=1,
        max_length=128,
        description="Текущий пароль для подтверждения удаления аккаунта",
        examples=["StrongPass123!"],
    )


class AccountOut(BaseModel):
    id: str = Field(description="Идентификатор пользователя", examples=["1"])
    email: str = Field(description="Нормализованный email пользователя", examples=["user@example.com"])
    created_at: datetime = Field(description="Дата и время создания аккаунта (UTC)")


class VoiceTextParseRequest(BaseModel):
    text: str = Field(
        min_length=1,
        max_length=1000,
        description="Текстовая или распознанная голосом фраза пользователя",
        examples=["Привет я в Магните у меня чек на 500 рублей"],
    )


class VoiceParseOut(BaseModel):
    transcript: str = Field(
        description="Распознанный или переданный текст команды",
        examples=["Привет, я в Магните, у меня чек на 500 рублей."],
    )
    amount_rub: str | None = Field(
        default=None,
        description="Извлечённая сумма покупки в рублях",
        examples=["500"],
    )
    category_code: str | None = Field(
        default=None,
        description="Определённый код категории кэшбэка",
        examples=["SUPERMARKETS"],
    )
    category_name: str | None = Field(
        default=None,
        description="Человекочитаемое название категории",
        examples=["Супермаркеты"],
    )
    merchant_id: str | None = Field(
        default=None,
        description="Идентификатор распознанного магазина/бренда (совпадает со списком фронтенда)",
        examples=["magnit"],
    )
    merchant_name: str | None = Field(
        default=None,
        description="Название распознанного магазина/бренда",
        examples=["Магнит"],
    )
    parser_source: Literal["rules", "qwen", "hybrid"] = Field(
        description="Способ извлечения параметров",
        examples=["rules"],
    )
    confidence: Literal["high", "medium", "low"] = Field(
        description="Уверенность разбора команды",
        examples=["high"],
    )
    matched_hint: str = Field(
        description="Краткая сводка распознанных параметров для показа пользователю",
        examples=["Магнит · Супермаркеты · 500 ₽"],
    )


class VoiceStatusOut(BaseModel):
    stt_available: bool = Field(description="Доступна ли локальная STT-модель")
    stt_model: str = Field(description="Имя/путь локальной STT-модели", examples=["gigaam-v3-e2e-rnnt"])
    llm_enabled: bool = Field(description="Включена ли дополнительная обработка локальной LLM (Qwen/Ollama)")
    llm_model: str = Field(description="Имя локальной LLM-модели", examples=["qwen2.5:1.5b"])
