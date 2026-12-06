import pandas as pd
import pytest

from src.infrastructure.mt5.market_data import MarketDataReader


def test_valid_ohlc():

    df = pd.DataFrame({
        "time": pd.to_datetime(
            ["2026-12-01 10:00:00"],
            utc=True,
        ),
        "open": [4200.0],
        "high": [4210.0],
        "low": [4195.0],
        "close": [4205.0],
        "tick_volume": [100],
        "spread": [20],
        "real_volume": [0],
    })

    invalid = (
        (df["high"] < df["low"])
        | (df["high"] < df["open"])
        | (df["high"] < df["close"])
        | (df["low"] > df["open"])
        | (df["low"] > df["close"])
    )

    assert not invalid.any()


def test_invalid_ohlc():

    df = pd.DataFrame({
        "open": [4200.0],
        "high": [4190.0],
        "low": [4195.0],
        "close": [4205.0],
    })

    invalid = (
        (df["high"] < df["low"])
        | (df["high"] < df["open"])
        | (df["high"] < df["close"])
        | (df["low"] > df["open"])
        | (df["low"] > df["close"])
    )

    assert invalid.any()