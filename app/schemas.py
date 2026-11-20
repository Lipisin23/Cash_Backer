from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    is_fallback: bool


class CardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    bank_name: str
    bank_slug: str
    slug: str
    name: str
    apply_url: HttpUrl | None


class RecommendationRequest(BaseModel):
    category_code: str = Field(min_length=1, max_length=80)
    amount_rub: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    scope: Literal["all", "my_cards"] = "all"


class RecommendationItem(BaseModel):
    rank: int
    card_id: int
    card_name: str
    bank_name: str
    cashback_rub: Decimal
    applied_rate_percent: Decimal
    is_fallback_rate: bool
    is_limit_capped: bool
    remaining_limit_rub: Decimal | None
    valid_until: date | None
    explanation: str


class RecommendationOut(BaseModel):
    query: RecommendationRequest
    top_3: list[RecommendationItem]
    all_results: list[RecommendationItem]
    applied_rounding: str = "FLOOR_RUB"
    calculated_at: datetime


class MyCardCreate(BaseModel):
    card_id: int
    custom_label: str | None = Field(default=None, max_length=200)
    selected_category_ids: list[int] = Field(default_factory=list)


class MyCardOut(MyCardCreate):
    id: int
    card: CardOut


class LimitPatch(BaseModel):
    used_cashback_rub: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
