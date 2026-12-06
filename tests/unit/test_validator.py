from decimal import Decimal

import pytest

from src.core.enums import Direction

from src.core.models import (
    RiskRequest,
    SymbolSpec,
)

from src.core.exceptions import RiskValidationError

from src.risk.validator import RiskValidator


def make_spec():

    return SymbolSpec(
        symbol="XAUUSD",
        contract_size=Decimal("100"),
        digits=2,
        point=Decimal("0.01"),
        trade_tick_size=Decimal("0.01"),
        trade_tick_value=Decimal("1"),
        trade_tick_value_profit=Decimal("1"),
        trade_tick_value_loss=Decimal("1"),
        volume_min=Decimal("0.01"),
        volume_max=Decimal("100"),
        volume_step=Decimal("0.01"),
        currency_base="XAU",
        currency_profit="USD",
        currency_margin="USD",
    )


def test_buy_sl_below_entry():

    request = RiskRequest(
        symbol="XAUUSD",
        direction=Direction.BUY,
        equity=Decimal("10000"),
        risk_percent=Decimal("0.5"),
        entry_price=Decimal("4200"),
        stop_loss=Decimal("4195"),
    )

    RiskValidator.validate_request(
        request,
        make_spec(),
    )


def test_buy_sl_above_entry():

    request = RiskRequest(
        symbol="XAUUSD",
        direction=Direction.BUY,
        equity=Decimal("10000"),
        risk_percent=Decimal("0.5"),
        entry_price=Decimal("4200"),
        stop_loss=Decimal("4205"),
    )

    with pytest.raises(RiskValidationError):

        RiskValidator.validate_request(
            request,
            make_spec(),
        )


def test_sell_sl_above_entry():

    request = RiskRequest(
        symbol="XAUUSD",
        direction=Direction.SELL,
        equity=Decimal("10000"),
        risk_percent=Decimal("0.5"),
        entry_price=Decimal("4200"),
        stop_loss=Decimal("4205"),
    )

    RiskValidator.validate_request(
        request,
        make_spec(),
    )