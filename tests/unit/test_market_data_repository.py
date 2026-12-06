import pandas as pd
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from src.infrastructure.database.connection import Base
from src.infrastructure.database.models import MarketBar
from src.infrastructure.database.repositories import MarketDataRepository


def test_save_large_bar_batch_and_update_existing_rows():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    dataframe = pd.DataFrame(
        {
            "time": pd.date_range(
                "2026-01-01",
                periods=5000,
                freq="min",
                tz="UTC",
            ),
            "open": [4200.0] * 5000,
            "high": [4201.0] * 5000,
            "low": [4199.0] * 5000,
            "close": [4200.5] * 5000,
            "tick_volume": [100] * 5000,
            "spread": [10] * 5000,
            "real_volume": [0] * 5000,
        }
    )

    with Session(engine) as session:
        repository = MarketDataRepository(session)

        assert repository.save_bars("XAUUSDm", "M15", dataframe) == 5000
        session.commit()

        updated_dataframe = dataframe.copy()
        updated_dataframe.loc[0, "close"] = 4202.0

        assert (
            repository.save_bars(
                "XAUUSDm",
                "M15",
                updated_dataframe,
            )
            == 5000
        )
        session.commit()

        row_count = session.scalar(
            select(func.count()).select_from(MarketBar)
        )
        updated_bar = session.scalar(
            select(MarketBar).where(
                MarketBar.timestamp
                == dataframe.loc[0, "time"].to_pydatetime()
            )
        )

    assert row_count == 5000
    assert updated_bar.close == 4202.0
