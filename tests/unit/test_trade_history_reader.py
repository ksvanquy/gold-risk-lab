from collections import namedtuple
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import MetaTrader5 as mt5
import pandas as pd
import pytest

from src.core.exceptions import MT5DataError
from src.infrastructure.mt5.trade_history import TradeHistoryReader


Deal = namedtuple(
    "Deal",
    (
        "ticket order time time_msc type entry magic position_id reason "
        "volume price commission swap profit fee symbol comment external_id"
    ),
)

Order = namedtuple(
    "Order",
    (
        "ticket time_setup time_setup_msc time_done time_done_msc "
        "time_expiration type type_time type_filling state magic "
        "position_id position_by_id reason volume_initial volume_current "
        "price_open sl tp price_current price_stoplimit symbol comment "
        "external_id"
    ),
)


def test_get_deals_normalizes_records_and_sorts_newest_first():
    client = Mock()
    date_from = datetime(2026, 12, 1, tzinfo=timezone.utc)
    date_to = datetime(2026, 12, 7, tzinfo=timezone.utc)
    records = [
        Deal(2, 20, 200, 200000, mt5.DEAL_TYPE_SELL, mt5.DEAL_ENTRY_OUT,
             0, 20, mt5.DEAL_REASON_SL, 0.1, 2000, -0.5, 0, -5, 0,
             "XAUUSDm", "", ""),
        Deal(1, 10, 100, 100000, mt5.DEAL_TYPE_BUY, mt5.DEAL_ENTRY_IN,
             0, 10, mt5.DEAL_REASON_CLIENT, 0.1, 1990, 0, 0, 0, 0,
             "XAUUSDm", "", ""),
    ]

    with patch(
        "src.infrastructure.mt5.trade_history.mt5.history_deals_get",
        return_value=records,
    ) as history_deals_get:
        dataframe = TradeHistoryReader(client).get_deals(date_from, date_to)

    assert list(dataframe["ticket"]) == [2, 1]
    assert list(dataframe["type"]) == ["SELL", "BUY"]
    assert list(dataframe["entry"]) == ["OUT", "IN"]
    assert dataframe.loc[0, "time"] == datetime.fromtimestamp(
        200,
        timezone.utc,
    )
    assert history_deals_get.call_args.args == (date_from, date_to)
    client.ensure_connected.assert_called_once()


def test_get_orders_normalizes_timestamp_fields_and_labels():
    client = Mock()
    date_from = datetime(2026, 12, 1, tzinfo=timezone.utc)
    date_to = datetime(2026, 12, 7, tzinfo=timezone.utc)
    record = Order(
        1, 100, 100000, 0, 0, 0, mt5.ORDER_TYPE_BUY_LIMIT,
        mt5.ORDER_TIME_GTC, mt5.ORDER_FILLING_RETURN,
        mt5.ORDER_STATE_CANCELED, 0, 0, 0, mt5.ORDER_REASON_CLIENT,
        0.1, 0, 1990, 0, 0, 1990, 0, "XAUUSDm", "", "",
    )

    with patch(
        "src.infrastructure.mt5.trade_history.mt5.history_orders_get",
        return_value=(record,),
    ) as history_orders_get:
        dataframe = TradeHistoryReader(client).get_orders(date_from, date_to)

    assert dataframe.loc[0, "type"] == "BUY_LIMIT"
    assert dataframe.loc[0, "type_time"] == "GTC"
    assert dataframe.loc[0, "type_filling"] == "RETURN"
    assert dataframe.loc[0, "state"] == "CANCELED"
    assert dataframe.loc[0, "time_setup"] == datetime.fromtimestamp(
        100,
        timezone.utc,
    )
    assert dataframe.loc[0, "time_done"] is pd.NaT
    history_orders_get.assert_called_once_with(date_from, date_to)


def test_empty_history_returns_a_dataframe_with_expected_columns():
    with patch(
        "src.infrastructure.mt5.trade_history.mt5.history_deals_get",
        return_value=(),
    ):
        dataframe = TradeHistoryReader(Mock()).get_deals(
            datetime(2026, 12, 1, tzinfo=timezone.utc),
            datetime(2026, 12, 2, tzinfo=timezone.utc),
        )

    assert dataframe.empty
    assert "ticket" in dataframe.columns
    assert "profit" in dataframe.columns


def test_mt5_history_errors_are_reported():
    with (
        patch(
            "src.infrastructure.mt5.trade_history.mt5.history_deals_get",
            return_value=None,
        ),
        patch(
            "src.infrastructure.mt5.trade_history.mt5.last_error",
            return_value=(-1, "history unavailable"),
        ),
        pytest.raises(MT5DataError, match="history unavailable"),
    ):
        TradeHistoryReader(Mock()).get_deals(
            datetime(2026, 12, 1, tzinfo=timezone.utc),
            datetime(2026, 12, 2, tzinfo=timezone.utc),
        )


def test_history_reader_rejects_naive_or_reversed_ranges():
    reader = TradeHistoryReader(Mock())
    start = datetime(2026, 12, 2, tzinfo=timezone.utc)

    with pytest.raises(ValueError, match="timezone-aware"):
        reader.get_deals(datetime(2026, 12, 1), start)

    with pytest.raises(ValueError, match="must not be after"):
        reader.get_orders(start, start - timedelta(days=1))
