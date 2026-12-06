from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import MetaTrader5 as mt5
import pandas as pd

from src.core.enums import Timeframe
from src.core.exceptions import MT5DataError
from src.core.models import MarketQuote
from src.infrastructure.mt5.client import MT5Client


TIMEFRAME_MAP = {
    Timeframe.M1: mt5.TIMEFRAME_M1,
    Timeframe.M5: mt5.TIMEFRAME_M5,
    Timeframe.M15: mt5.TIMEFRAME_M15,
    Timeframe.M30: mt5.TIMEFRAME_M30,
    Timeframe.H1: mt5.TIMEFRAME_H1,
    Timeframe.H4: mt5.TIMEFRAME_H4,
    Timeframe.D1: mt5.TIMEFRAME_D1,
}


class MarketDataReader:

    def __init__(self, client: MT5Client):
        self.client = client

    def get_current_quote(self, symbol: str) -> MarketQuote:
        self.client.ensure_connected()

        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            raise MT5DataError(
                f"Cannot retrieve current quote for {symbol}: {mt5.last_error()}"
            )

        if (
            tick.bid is None
            or tick.ask is None
            or tick.time is None
            or tick.bid <= 0
            or tick.ask <= 0
            or tick.ask < tick.bid
            or tick.time <= 0
        ):
            raise MT5DataError(
                f"Invalid current quote returned for {symbol}."
            )

        return MarketQuote(
            symbol=symbol,
            bid=Decimal(str(tick.bid)),
            ask=Decimal(str(tick.ask)),
            captured_at=datetime.fromtimestamp(
                tick.time,
                timezone.utc,
            ),
        )

    def get_rates(
        self,
        symbol: str,
        timeframe: Timeframe,
        count: int = 5000,
    ) -> pd.DataFrame:

        self.client.ensure_connected()

        if count <= 0:
            raise ValueError("count must be positive")

        mt5_timeframe = TIMEFRAME_MAP[timeframe]

        # Position 0 is the currently forming candle.
        # Position 1 starts from the latest closed candle.
        rates = mt5.copy_rates_from_pos(
            symbol,
            mt5_timeframe,
            1,
            count,
        )

        if rates is None:
            raise MT5DataError(
                f"Cannot retrieve rates: {mt5.last_error()}"
            )

        if len(rates) == 0:
            raise MT5DataError(
                f"No market data returned for {symbol}"
            )

        return self._normalize_rates(rates)

    def iter_all_rates(
        self,
        symbol: str,
        timeframe: Timeframe,
        batch_size: int = 5000,
    ) -> Iterator[pd.DataFrame]:
        self.client.ensure_connected()

        if batch_size <= 0:
            raise ValueError("batch_size must be positive")

        mt5_timeframe = TIMEFRAME_MAP[timeframe]
        latest_closed = mt5.copy_rates_from_pos(
            symbol,
            mt5_timeframe,
            1,
            1,
        )

        if latest_closed is None:
            raise MT5DataError(
                f"Cannot retrieve latest rates: {mt5.last_error()}"
            )

        if len(latest_closed) == 0:
            raise MT5DataError(
                f"No market data returned for {symbol}"
            )

        cursor = datetime.fromtimestamp(
            int(latest_closed["time"][0]),
            timezone.utc,
        )

        while True:
            rates = mt5.copy_rates_from(
                symbol,
                mt5_timeframe,
                cursor,
                batch_size,
            )

            if rates is None:
                raise MT5DataError(
                    f"Cannot retrieve historical rates for {symbol}: "
                    f"{mt5.last_error()}"
                )

            if len(rates) == 0:
                return

            yield self._normalize_rates(rates)

            if len(rates) < batch_size:
                return

            oldest_timestamp = int(rates["time"].min())
            next_cursor = datetime.fromtimestamp(
                oldest_timestamp,
                timezone.utc,
            ) - timedelta(seconds=1)

            if next_cursor >= cursor:
                raise MT5DataError(
                    "Historical rate pagination did not move backward."
                )

            cursor = next_cursor

    @staticmethod
    def _normalize_rates(
        rates,
    ) -> pd.DataFrame:
        df = pd.DataFrame(rates)

        df["time"] = pd.to_datetime(
            df["time"],
            unit="s",
            utc=True,
        )

        df = df.sort_values("time")
        df = df.drop_duplicates(
            subset=["time"],
            keep="last",
        )

        required_columns = [
            "time",
            "open",
            "high",
            "low",
            "close",
            "tick_volume",
            "spread",
            "real_volume",
        ]

        df = df[required_columns].reset_index(drop=True)

        if df[required_columns].isnull().any().any():
            raise MT5DataError(
                "Market data contains null values."
            )

        invalid_ohlc = (
            (df["high"] < df["low"])
            | (df["high"] < df["open"])
            | (df["high"] < df["close"])
            | (df["low"] > df["open"])
            | (df["low"] > df["close"])
        )

        if invalid_ohlc.any():
            raise MT5DataError(
                "Invalid OHLC data detected."
            )

        return df