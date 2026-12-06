from decimal import Decimal

import pytest

from src.core.exceptions import RiskCalculationError
from src.core.models import SymbolSpec
from src.risk.position_sizing import PositionSizer


def make_spec(
    volume_min=Decimal("0.01"),
    volume_max=Decimal("100"),
    volume_step=Decimal("0.01"),
):

    return SymbolSpec(
        symbol="XAUUSD",
        contract_size=Decimal("100"),
        digits=2,
        point=Decimal("0.01"),
        trade_tick_size=Decimal("0.01"),
        trade_tick_value=Decimal("1"),
        trade_tick_value_profit=Decimal("1"),
        trade_tick_value_loss=Decimal("1"),
        volume_min=volume_min,
        volume_max=volume_max,
        volume_step=volume_step,
        currency_base="XAU",
        currency_profit="USD",
        currency_margin="USD",
    )


def test_normalize_volume():

    spec = make_spec()

    result = PositionSizer.normalize_volume(
        Decimal("0.137"),
        spec,
    )

    assert result == Decimal("0.13")


def test_normalize_exact_volume():

    spec = make_spec()

    result = PositionSizer.normalize_volume(
        Decimal("0.10"),
        spec,
    )

    assert result == Decimal("0.10")


def test_volume_below_minimum_is_clamped_to_minimum():

    spec = make_spec()

    result = PositionSizer.normalize_volume(
        Decimal("0.005"),
        spec,
    )

    assert result == Decimal("0.01")


def test_volume_steps_are_anchored_at_broker_minimum():
    spec = make_spec(
        volume_min=Decimal("0.03"),
        volume_step=Decimal("0.02"),
    )

    result = PositionSizer.normalize_volume(
        Decimal("0.08"),
        spec,
    )

    assert result == Decimal("0.07")


def test_volume_above_broker_maximum_is_rejected():
    spec = make_spec(
        volume_max=Decimal("0.10"),
    )

    with pytest.raises(
        RiskCalculationError,
        match="Calculated volume exceeds broker maximum.",
    ):
        PositionSizer.normalize_volume(
            Decimal("0.11"),
            spec,
        )