import os
from collections.abc import Iterator
from decimal import Decimal

import MetaTrader5 as mt5
import pytest

from config.settings import settings
from src.core.enums import Direction
from src.core.exceptions import RiskCalculationError
from src.core.models import RiskRequest, SymbolSpec
from src.infrastructure.mt5.account_reader import AccountReader
from src.infrastructure.mt5.client import MT5Client
from src.infrastructure.mt5.market_data import MarketDataReader
from src.risk.calculator import RiskCalculator
from src.risk.position_sizing import PositionSizer


@pytest.fixture(scope="module")
def mt5_demo_context() -> Iterator[tuple[MT5Client, str, SymbolSpec]]:
    if os.getenv("RUN_MT5_DEMO_TESTS") != "1":
        pytest.skip(
            "Set RUN_MT5_DEMO_TESTS=1 to connect to the configured MT5 demo."
        )

    client = MT5Client()
    client.connect()

    try:
        symbol = settings.default_symbol
        info = mt5.symbol_info(symbol)
        if info is None:
            pytest.fail(
                f"MT5 has no symbol info for {symbol!r}: {mt5.last_error()}"
            )

        spec = SymbolSpec(
            symbol=info.name,
            contract_size=Decimal(str(info.trade_contract_size)),
            digits=info.digits,
            point=Decimal(str(info.point)),
            trade_tick_size=Decimal(str(info.trade_tick_size)),
            trade_tick_value=Decimal(str(info.trade_tick_value)),
            trade_tick_value_profit=Decimal(
                str(info.trade_tick_value_profit)
            ),
            trade_tick_value_loss=Decimal(
                str(info.trade_tick_value_loss)
            ),
            volume_min=Decimal(str(info.volume_min)),
            volume_max=Decimal(str(info.volume_max)),
            volume_step=Decimal(str(info.volume_step)),
            currency_base=info.currency_base,
            currency_profit=info.currency_profit,
            currency_margin=info.currency_margin,
        )

        yield client, symbol, spec
    finally:
        client.disconnect()


@pytest.mark.mt5_demo
def test_connected_mt5_account_is_demo(
    mt5_demo_context: tuple[MT5Client, str, SymbolSpec],
):
    client, _, _ = mt5_demo_context
    snapshot = AccountReader(client).get_account_snapshot()

    assert snapshot.is_demo


@pytest.mark.mt5_demo
@pytest.mark.parametrize(
    "direction",
    [Direction.BUY, Direction.SELL],
)
def test_profit_calculator_matches_live_mt5(
    mt5_demo_context: tuple[MT5Client, str, SymbolSpec],
    direction: Direction,
):
    _, symbol, spec = mt5_demo_context
    tick = mt5.symbol_info_tick(symbol)
    assert tick is not None, f"MT5 returned no quote for {symbol!r}"

    entry = Decimal(
        str(tick.ask if direction == Direction.BUY else tick.bid)
    )
    distance = spec.trade_tick_size * Decimal("100")

    if direction == Direction.BUY:
        loss_exit = entry - distance
        profit_exit = entry + distance * 2
        order_type = mt5.ORDER_TYPE_BUY
    else:
        loss_exit = entry + distance
        profit_exit = entry - distance * 2
        order_type = mt5.ORDER_TYPE_SELL

    volume = spec.volume_min

    for exit_price, expected_sign in (
        (loss_exit, -1),
        (profit_exit, 1),
    ):
        direct_profit = mt5.order_calc_profit(
            order_type,
            symbol,
            float(volume),
            float(entry),
            float(exit_price),
        )
        assert direct_profit is not None, (
            f"MT5 order_calc_profit failed: {mt5.last_error()}"
        )

        app_profit = RiskCalculator._calculate_profit(
            symbol=symbol,
            direction=direction,
            volume=volume,
            entry=entry,
            exit_price=exit_price,
        )

        assert float(app_profit) == pytest.approx(
            direct_profit,
            abs=1e-8,
        )
        assert app_profit * expected_sign > 0


@pytest.mark.mt5_demo
def test_market_data_reader_returns_live_quote(
    mt5_demo_context: tuple[MT5Client, str, SymbolSpec],
):
    client, symbol, _ = mt5_demo_context

    quote = MarketDataReader(client).get_current_quote(symbol)

    assert quote.symbol == symbol
    assert quote.bid > 0
    assert quote.ask >= quote.bid


@pytest.mark.mt5_demo
def test_live_risk_calculation_respects_volume_steps_and_risk_budget(
    mt5_demo_context: tuple[MT5Client, str, SymbolSpec],
):
    _, symbol, spec = mt5_demo_context
    tick = mt5.symbol_info_tick(symbol)
    assert tick is not None, f"MT5 returned no quote for {symbol!r}"

    entry = Decimal(str(tick.ask))
    distance = spec.trade_tick_size * Decimal("100")
    request = RiskRequest(
        symbol=symbol,
        direction=Direction.BUY,
        equity=Decimal("856.43"),
        risk_percent=Decimal("1"),
        entry_price=entry,
        stop_loss=entry - distance,
        take_profit=entry + distance * 2,
    )

    result = RiskCalculator().calculate(
        request=request,
        spec=spec,
    )

    assert result.estimated_loss <= result.risk_amount
    assert result.final_volume >= spec.volume_min
    assert result.final_volume <= spec.volume_max
    assert (
        (result.final_volume - spec.volume_min) % spec.volume_step
        == 0
    )
    assert result.estimated_margin is not None
    assert result.reward_risk_ratio == pytest.approx(Decimal("2"))


@pytest.mark.mt5_demo
def test_live_risk_calculation_rejects_minimum_lot_over_budget(
    mt5_demo_context: tuple[MT5Client, str, SymbolSpec],
):
    _, symbol, spec = mt5_demo_context
    request = RiskRequest(
        symbol=symbol,
        direction=Direction.BUY,
        equity=Decimal("856.43"),
        risk_percent=Decimal("0.5"),
        entry_price=Decimal("3794"),
        stop_loss=Decimal("3600"),
    )

    minimum_lot_loss = mt5.order_calc_profit(
        mt5.ORDER_TYPE_BUY,
        symbol,
        float(spec.volume_min),
        float(request.entry_price),
        float(request.stop_loss),
    )
    assert minimum_lot_loss is not None, (
        f"MT5 order_calc_profit failed: {mt5.last_error()}"
    )
    assert abs(Decimal(str(minimum_lot_loss))) > (
        request.equity * request.risk_percent / Decimal("100")
    )

    with pytest.raises(
        RiskCalculationError,
        match="Minimum volume exceeds risk budget.",
    ):
        RiskCalculator().calculate(
            request=request,
            spec=spec,
        )


@pytest.mark.mt5_demo
def test_live_volume_sizing_uses_broker_spec(
    mt5_demo_context: tuple[MT5Client, str, SymbolSpec],
):
    _, _, spec = mt5_demo_context
    raw_volume = (
        spec.volume_min
        + spec.volume_step * Decimal("1.9")
    )

    volume = PositionSizer.normalize_volume(
        raw_volume,
        spec,
    )

    assert volume == spec.volume_min + spec.volume_step
    assert volume <= raw_volume
    assert volume <= spec.volume_max
