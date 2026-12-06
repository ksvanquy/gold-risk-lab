from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from src.core.enums import Direction, RiskStatus


class AccountSnapshot(BaseModel):

    model_config = ConfigDict(
        frozen=True,
    )

    login: int
    server: str
    currency: str
    is_demo: bool

    balance: Decimal
    equity: Decimal

    margin: Decimal
    margin_free: Decimal
    margin_level: Decimal | None = None

    leverage: int

    captured_at: datetime


class MarketQuote(BaseModel):

    model_config = ConfigDict(
        frozen=True,
    )

    symbol: str
    bid: Decimal
    ask: Decimal
    captured_at: datetime


class SymbolSpec(BaseModel):

    model_config = ConfigDict(
        frozen=True,
    )

    symbol: str

    contract_size: Decimal

    digits: int
    point: Decimal

    trade_tick_size: Decimal
    trade_tick_value: Decimal
    trade_tick_value_profit: Decimal
    trade_tick_value_loss: Decimal

    volume_min: Decimal
    volume_max: Decimal
    volume_step: Decimal

    currency_base: str
    currency_profit: str
    currency_margin: str


class RiskRequest(BaseModel):

    symbol: str

    direction: Direction

    equity: Decimal = Field(gt=0)
    risk_percent: Decimal = Field(gt=0, le=100)

    entry_price: Decimal = Field(gt=0)
    stop_loss: Decimal = Field(gt=0)

    take_profit: Decimal | None = None

    setup_label: str | None = None


class RiskResult(BaseModel):

    status: RiskStatus

    risk_amount: Decimal
    stop_distance: Decimal

    loss_per_lot: Decimal

    raw_volume: Decimal
    final_volume: Decimal

    estimated_loss: Decimal

    estimated_margin: Decimal | None = None

    reward_risk_ratio: Decimal | None = None

    rejection_reasons: list[str] = Field(
        default_factory=list
    )

    created_at: datetime