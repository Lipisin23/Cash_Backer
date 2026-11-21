from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Bank(Base):
    __tablename__ = "banks"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    accent_color: Mapped[str] = mapped_column(String(20), default="#64748b")
    cards: Mapped[list["Card"]] = relationship(back_populates="bank")


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    icon: Mapped[str] = mapped_column(String(60), default="sparkles")
    is_fallback: Mapped[bool] = mapped_column(Boolean, default=False)


class Card(Base):
    __tablename__ = "cards"
    id: Mapped[int] = mapped_column(primary_key=True)
    bank_id: Mapped[int] = mapped_column(ForeignKey("banks.id"), index=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    apply_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    requires_category_selection: Mapped[bool] = mapped_column(Boolean, default=False)
    max_selected_categories: Mapped[int] = mapped_column(Integer, default=0)
    reward_label: Mapped[str] = mapped_column(String(120), default="Рубли")
    is_cash_rub: Mapped[bool] = mapped_column(Boolean, default=True)
    highlights: Mapped[str] = mapped_column(Text, default="")
    caveats: Mapped[list[str]] = mapped_column(JSON, default=list)
    bank: Mapped[Bank] = relationship(back_populates="cards")
    rules: Mapped[list["CashbackRule"]] = relationship(back_populates="card", cascade="all, delete-orphan")


class CashbackRule(Base):
    __tablename__ = "cashback_rules"
    __table_args__ = (UniqueConstraint("card_id", "category_id", "valid_from", name="uq_rule_version"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("cards.id"), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), index=True)
    rate_percent: Mapped[Decimal] = mapped_column(Numeric(7, 3))
    monthly_limit_rub: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    min_purchase_rub: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"))
    rounding_mode: Mapped[str] = mapped_column(String(30), default="FLOOR_RUB")
    valid_from: Mapped[date] = mapped_column(Date)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    requires_monthly_selection: Mapped[bool] = mapped_column(Boolean, default=False)
    rule_hash: Mapped[str] = mapped_column(String(64), unique=True)
    card: Mapped[Card] = relationship(back_populates="rules")
    category: Mapped[Category] = relationship()


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str | None] = mapped_column(String(320), unique=True, index=True, nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    session_token: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    cards: Mapped[list["UserCard"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    purchases: Mapped[list["PurchaseStat"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    sessions: Mapped[list["UserSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")


def default_session_expiry() -> datetime:
    return utc_now() + timedelta(days=30)


class UserSession(Base):
    __tablename__ = "user_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime, default=default_session_expiry, index=True)
    user: Mapped[User] = relationship(back_populates="sessions")


class UserCard(Base):
    __tablename__ = "user_cards"
    __table_args__ = (UniqueConstraint("user_id", "card_id", name="uq_user_cards_user_card"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("cards.id"), index=True)
    custom_label: Mapped[str | None] = mapped_column(String(200), nullable=True)
    selected_category_codes: Mapped[list[str]] = mapped_column(JSON, default=list)
    user: Mapped[User] = relationship(back_populates="cards")
    card: Mapped[Card] = relationship()
    limits: Mapped[list["UserMonthlyLimit"]] = relationship(back_populates="user_card", cascade="all, delete-orphan")


class UserMonthlyLimit(Base):
    __tablename__ = "user_monthly_limits"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_card_id: Mapped[int] = mapped_column(ForeignKey("user_cards.id"), index=True)
    period_ym: Mapped[str] = mapped_column(String(7), index=True)
    used_cashback_rub: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"))
    user_card: Mapped[UserCard] = relationship(back_populates="limits")


class PurchaseStat(Base):
    __tablename__ = "purchase_stats"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("cards.id"), index=True)
    category_code: Mapped[str] = mapped_column(String(80))
    amount_rub: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    cashback_rub: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    user: Mapped[User] = relationship(back_populates="purchases")
    card: Mapped[Card] = relationship()
