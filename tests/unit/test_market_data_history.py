from unittest.mock import Mock, patch

import numpy as np
import pytest

from src.core.enums import Timeframe
from src.core.exceptions import MT5DataError
from src.infrastructure.mt5.market_data import (
    TIMEFRAME_MAP,
    MarketDataReader,
)


RATE_DTYPE = [
    ("time", "i8"),
    ("open", "f8"),
    ("high", "f8"),
    ("low", "f8"),
    ("close", "f8"),
    ("tick_volume", "i8"),
    ("spread", "i4"),
    ("real_volume", "i8"),
]


def make_rates(timestamps):
    return np.array(
        [
            (timestamp, 100.0, 101.0, 99.0, 100.5, 100, 10, 0)
            for timestamp in timestamps
        ],
        dtype=RATE_DTYPE,
    )


def test_iter_all_rates_pages_back_to_earliest_available_history():
    available_rates = make_rates([100, 200, 300, 400, 500])

    def copy_rates_from(symbol, timeframe, date_from, count):
        cutoff = int(date_from.timestamp())
        available = available_rates[
            available_rates["time"] <= cutoff
        ]
        return available[-count:]

    with (
        patch(
            "src.infrastructure.mt5.market_data.mt5.copy_rates_from_pos",
            return_value=make_rates([500]),
        ) as latest_rates,
        patch(
            "src.infrastructure.mt5.market_data.mt5.copy_rates_from",
            side_effect=copy_rates_from,
        ) as historical_rates,
    ):
        batches = list(
            MarketDataReader(Mock()).iter_all_rates(
                symbol="XAUUSDm",
                timeframe=Timeframe.M15,
                batch_size=2,
            )
        )

    assert latest_rates.call_args.args == (
        "XAUUSDm",
        TIMEFRAME_MAP[Timeframe.M15],
        1,
        1,
    )
    assert [len(batch) for batch in batches] == [2, 2, 1]
    assert [
        int(timestamp.timestamp())
        for batch in batches
        for timestamp in batch["time"]
    ] == [400, 500, 200, 300, 100]
    assert historical_rates.call_count == 3


def test_iter_all_rates_reports_no_history():
    with patch(
        "src.infrastructure.mt5.market_data.mt5.copy_rates_from_pos",
        return_value=make_rates([]),
    ):
        with pytest.raises(
            MT5DataError,
            match="No market data returned",
        ):
            list(
                MarketDataReader(Mock()).iter_all_rates(
                    symbol="XAUUSDm",
                    timeframe=Timeframe.M15,
                )
            )
