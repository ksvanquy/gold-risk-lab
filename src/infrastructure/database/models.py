from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.infrastructure.database.connection import Base


class Account(Base):

    __tablename__ = "accounts"

    __table_args__ = (
        UniqueConstraint(
            "login",
            "server",
            name="uq_account_login_server",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    login: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    server: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    currency: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    leverage: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )


class AccountSnapshot(Base):

    __tablename__ = "account_snapshots"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    account_id: Mapped[int] = mapped_column(
        ForeignKey("accounts.id"),
        nullable=False,
        index=True,
    )

    balance: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    equity: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    margin: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    margin_free: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    margin_level: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 8),
        nullable=True,
    )

    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )


class SymbolSpecification(Base):

    __tablename__ = "symbol_specs"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    symbol: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    contract_size: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    digits: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    point: Mapped[Decimal] = mapped_column(
        Numeric(20, 10),
        nullable=False,
    )

    trade_tick_size: Mapped[Decimal] = mapped_column(
        Numeric(20, 10),
        nullable=False,
    )

    trade_tick_value: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    trade_tick_value_profit: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    trade_tick_value_loss: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    volume_min: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    volume_max: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    volume_step: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    currency_base: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    currency_profit: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    currency_margin: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )


class MarketBar(Base):

    __tablename__ = "market_bars"

    __table_args__ = (
        UniqueConstraint(
            "symbol",
            "timeframe",
            "timestamp",
            name="uq_market_bar",
        ),
        CheckConstraint(
            "high >= low",
            name="ck_bar_high_low",
        ),
        Index(
            "ix_market_symbol_time",
            "symbol",
            "timeframe",
            "timestamp",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    symbol: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    timeframe: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    open: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    high: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    low: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    close: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    tick_volume: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    spread: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    real_volume: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )


class RiskCalculation(Base):

    __tablename__ = "risk_calculations"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    account_snapshot_id: Mapped[int] = mapped_column(
        ForeignKey("account_snapshots.id"),
        nullable=False,
    )

    symbol_spec_id: Mapped[int] = mapped_column(
        ForeignKey("symbol_specs.id"),
        nullable=False,
    )

    direction: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    entry_price: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    stop_loss: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    take_profit: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 8),
        nullable=True,
    )

    risk_percent: Mapped[Decimal] = mapped_column(
        Numeric(10, 6),
        nullable=False,
    )

    risk_amount: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    lot_size: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    estimated_loss: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )

    estimated_margin: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 8),
        nullable=True,
    )

    reward_risk_ratio: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 8),
        nullable=True,
    )

    setup_label: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    rejection_reasons: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )