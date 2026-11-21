from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class BankOut(BaseModel):
    id: str
    slug: str
    name: str
    accent_color: str


class CategoryOut(BaseModel):
    id: str
    code: str
    name: str
    icon: str
    is_fallback: bool


class CashbackRuleOut(BaseModel):
    id: str
    card_id: str
    category_code: str
    category_name: str
    rate_percent: str
    monthly_limit_rub: str | None
    min_purchase_rub: str
    rounding_mode: str
    valid_from: date
    valid_to: date | None
    requires_monthly_selection: bool
    rule_hash: str


class TopCategoryOut(BaseModel):
    category_code: str
    category_name: str
    rate_percent: str


class CardSummaryOut(BaseModel):
    id: str
    slug: str
    name: str
    bank: BankOut
    apply_url: str
    is_active: bool
    requires_category_selection: bool
    max_selected_categories: int
    reward_label: str
    is_cash_rub: bool
    highlights: str
    caveats: list[str]
    top_categories: list[TopCategoryOut]


class CardDetailOut(CardSummaryOut):
    rules: list[CashbackRuleOut]
    expired_rules_count: int


class RecommendationRequest(BaseModel):
    category_code: str = Field(min_length=1, max_length=80)
    amount_rub: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    scope: Literal["all", "my_cards"] = "all"


class RecommendationQueryOut(BaseModel):
    category: str
    amount_rub: str
    scope: Literal["all", "my_cards"]


class RecommendationItem(BaseModel):
    rank: int
    card_id: str
    card_slug: str
    card_name: str
    bank_name: str
    bank_slug: str
    bank_accent: str
    reward_label: str
    is_cash_rub: bool
    cashback_rub: str
    applied_rate_percent: str
    is_fallback_rate: bool
    is_limit_capped: bool
    is_user_card: bool
    remaining_limit_rub: str | None
    monthly_limit_rub: str | None
    valid_until: date | None
    explanation: str
    reason_code: str
    apply_url: str


class BetterCatalogOfferOut(BaseModel):
    card_id: str
    card_name: str
    bank_name: str
    cashback_rub: str
    delta_rub: str
    applied_rate_percent: str
    apply_url: str


class RecommendationOut(BaseModel):
    query: RecommendationQueryOut
    top_3: list[RecommendationItem]
    all_results: list[RecommendationItem]
    better_catalog_offer: BetterCatalogOfferOut | None = None
    applied_rounding: str = "FLOOR_RUB"
    calculated_at: datetime


class MyCardCreate(BaseModel):
    card_id: str = Field(min_length=1, max_length=80)
    custom_label: str | None = Field(default=None, max_length=200)
    selected_category_codes: list[str] = Field(default_factory=list, max_length=20)


class MyCardCategoriesPatch(BaseModel):
    selected_category_codes: list[str] = Field(default_factory=list, max_length=20)


class LimitPatch(BaseModel):
    used_cashback_rub: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class UserCardOut(BaseModel):
    id: str
    card_id: str
    card: CardDetailOut
    custom_label: str | None
    selected_category_codes: list[str]
    used_cashback_rub: str
    period_ym: str


class PurchaseStatCreate(BaseModel):
    card_id: str = Field(min_length=1, max_length=80)
    category_code: str = Field(min_length=1, max_length=80)
    amount_rub: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    cashback_rub: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)


class PurchaseStatEntryOut(BaseModel):
    id: str
    card_id: str
    card_name: str
    bank_name: str
    category_code: str
    category_name: str
    amount_rub: str
    cashback_rub: str
    created_at: datetime


class MonthlyStatsOut(BaseModel):
    period_ym: str
    total_cashback_rub: str
    total_spent_rub: str
    purchases_count: int
    recent_purchases: list[PurchaseStatEntryOut]


class RegisterRequest(BaseModel):
    email: EmailStr = Field(max_length=320)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr = Field(max_length=320)
    password: str = Field(min_length=1, max_length=128)


class DeleteAccountRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)


class AccountOut(BaseModel):
    id: str
    email: str
    created_at: datetime
