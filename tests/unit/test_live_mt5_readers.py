from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock, patch

import MetaTrader5 as mt5
import pytest

from src.core.exceptions import MT5DataError
from src.infrastructure.mt5.account_reader import AccountReader
from src.infrastructure.mt5.market_data import MarketDataReader


@patch(
    "src.infrastructure.mt5.account_reader.mt5.account_info",
    return_value=SimpleNamespace(
        login=123,
        server="Demo",
        currency="USC",
        trade_mode=mt5.ACCOUNT_TRADE_MODE_DEMO,
        balance=1000.0,
        equity=1000.0,
        margin=0.0,
        margin_free=1000.0,
        margin_level=0.0,
        leverage=1000,
    ),
)
def test_account_reader_identifies_demo_account(mock_account_info):
    client = Mock()

    snapshot = AccountReader(client).get_account_snapshot()

    assert snapshot.is_demo
    assert snapshot.currency == "USC"
    client.ensure_connected.assert_called_once()
    mock_account_info.assert_called_once()


@patch(
    "src.infrastructure.mt5.market_data.mt5.symbol_info_tick",
    return_value=SimpleNamespace(
        bid=3794.123,
        ask=3794.223,
        time=1796600000,
    ),
)
def test_market_data_reader_returns_live_quote(mock_symbol_info_tick):
    client = Mock()

    quote = MarketDataReader(client).get_current_quote("XAUUSDm")

    assert quote.symbol == "XAUUSDm"
    assert quote.bid == Decimal("3794.123")
    assert quote.ask == Decimal("3794.223")
    assert quote.ask > quote.bid
    assert quote.captured_at == datetime.fromtimestamp(
        1796600000,
        timezone.utc,
    )
    mock_symbol_info_tick.assert_called_once_with("XAUUSDm")
    client.ensure_connected.assert_called_once()


@patch(
    "src.infrastructure.mt5.market_data.mt5.last_error",
    return_value=(-1, "no quote"),
)
@patch(
    "src.infrastructure.mt5.market_data.mt5.symbol_info_tick",
    return_value=None,
)
def test_market_data_reader_reports_missing_quote(
    mock_symbol_info_tick,
    mock_last_error,
):
    with pytest.raises(
        MT5DataError,
        match="Cannot retrieve current quote",
    ):
        MarketDataReader(Mock()).get_current_quote("XAUUSDm")

    mock_last_error.assert_called_once()
