import pandas as pd
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from src.core.enums import Timeframe
from src.infrastructure.database.connection import Base
from src.infrastructure.database.models import MarketBar
from src.services.market_data_service import MarketDataService


class FakeHistoryReader:
    def __init__(self, batches):
        self.batches = batches

    def iter_all_rates(self, symbol, timeframe):
        yield from self.batches


def make_batch(start, periods):
    times = pd.date_range(
        "2026-01-01",
        periods=start + periods,
        freq="min",
        tz="UTC",
    )[start:]
    return pd.DataFrame(
        {
            "time": times,
            "open": [4200.0] * periods,
            "high": [4201.0] * periods,
            "low": [4199.0] * periods,
            "close": [4200.5] * periods,
            "tick_volume": [100] * periods,
            "spread": [10] * periods,
            "real_volume": [0] * periods,
        }
    )


def test_sync_all_bars_saves_all_batches_and_returns_recent_preview():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    recent_batch = make_batch(1000, 1200)
    older_batch = make_batch(0, 1000)

    with Session(engine) as session:
        service = MarketDataService(
            reader=FakeHistoryReader([recent_batch, older_batch]),
            session=session,
        )

        preview, saved_count = service.sync_all_bars(
            symbol="XAUUSDm",
            timeframe=Timeframe.M15,
        )

        row_count = session.scalar(
            select(func.count()).select_from(MarketBar)
        )

    assert saved_count == 2200
    assert row_count == 2200
    assert len(preview) == 1000
    assert preview["time"].min() == recent_batch["time"].iloc[-1000]
