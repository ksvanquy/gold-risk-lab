from decimal import Decimal
from unittest.mock import call, patch

import MetaTrader5 as mt5
import pytest

from src.core.enums import Direction, RiskStatus
from src.core.exceptions import RiskCalculationError

from src.core.models import (
    RiskRequest,
    SymbolSpec,
)

from src.risk.calculator import RiskCalculator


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


def make_request():

    return RiskRequest(
        symbol="XAUUSD",
        direction=Direction.BUY,
        equity=Decimal("10000"),
        risk_percent=Decimal("0.5"),
        entry_price=Decimal("4200"),
        stop_loss=Decimal("4195"),
        take_profit=Decimal("4210"),
    )


@patch(
    "src.risk.calculator.mt5.order_calc_margin",
    return_value=50.0,
)
@patch(
    "src.risk.calculator.mt5.order_calc_profit",
)
def test_calculate_risk(
    mock_profit,
    mock_margin,
):

    # 1 lot loses 500 USD at SL.
    # 0.1 lot loses 50 USD.
    # 0.1 lot gains 100 USD at TP.

    def profit_side(
        order_type,
        symbol,
        volume,
        price_open,
        price_close,
    ):

        if price_close < price_open:
            return -500.0 * volume

        return 1000.0 * volume

    mock_profit.side_effect = profit_side

    calculator = RiskCalculator()

    result = calculator.calculate(
        request=make_request(),
        spec=make_spec(),
        free_margin=Decimal("1000"),
    )

    assert result.status == RiskStatus.VALID

    assert result.risk_amount == Decimal("50")

    assert result.final_volume == Decimal("0.10")

    assert result.estimated_loss == Decimal("50.0")

    assert result.reward_risk_ratio == Decimal("2")

    assert mock_profit.call_args_list == [
        call(
            mt5.ORDER_TYPE_BUY,
            "XAUUSD",
            1.0,
            4200.0,
            4195.0,
        ),
        call(
            mt5.ORDER_TYPE_BUY,
            "XAUUSD",
            0.1,
            4200.0,
            4195.0,
        ),
        call(
            mt5.ORDER_TYPE_BUY,
            "XAUUSD",
            0.1,
            4200.0,
            4210.0,
        ),
    ]


@patch(
    "src.risk.calculator.mt5.order_calc_margin",
    return_value=50.0,
)
@patch(
    "src.risk.calculator.mt5.order_calc_profit",
)
def test_minimum_volume_exceeds_risk_budget(
    mock_profit,
    mock_margin,
):
    mock_profit.side_effect = (
        lambda order_type, symbol, volume, entry, exit_price:
        -abs(entry - exit_price) * 100 * volume
    )

    request = RiskRequest(
        symbol="XAUUSD",
        direction=Direction.BUY,
        equity=Decimal("856.43"),
        risk_percent=Decimal("0.5"),
        entry_price=Decimal("3794"),
        stop_loss=Decimal("3600"),
        take_profit=Decimal("4210"),
    )

    with pytest.raises(
        RiskCalculationError,
        match="Minimum volume exceeds risk budget.",
    ):
        RiskCalculator().calculate(
            request=request,
            spec=make_spec(),
            free_margin=Decimal("1000"),
        )

    assert mock_profit.call_args_list == [
        call(
            mt5.ORDER_TYPE_BUY,
            "XAUUSD",
            1.0,
            3794.0,
            3600.0,
        ),
        call(
            mt5.ORDER_TYPE_BUY,
            "XAUUSD",
            0.01,
            3794.0,
            3600.0,
        ),
    ]


@patch(
    "src.risk.calculator.mt5.order_calc_profit",
    return_value=-12.5,
)
def test_sell_profit_calculation_uses_mt5_sell_order(mock_profit):
    result = RiskCalculator._calculate_profit(
        symbol="XAUUSD",
        direction=Direction.SELL,
        volume=Decimal("0.02"),
        entry=Decimal("4200.125"),
        exit_price=Decimal("4205.125"),
    )

    assert result == Decimal("-12.5")
    mock_profit.assert_called_once_with(
        mt5.ORDER_TYPE_SELL,
        "XAUUSD",
        0.02,
        4200.125,
        4205.125,
    )