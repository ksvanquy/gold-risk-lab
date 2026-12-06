from sqlalchemy.orm import Session

from src.core.enums import Timeframe
from src.core.exceptions import MT5DataError

from src.infrastructure.mt5.market_data import MarketDataReader

from src.infrastructure.database.repositories import (
    MarketDataRepository,
)


class MarketDataService:

    def __init__(
        self,
        reader: MarketDataReader,
        session: Session,
    ):

        self.reader = reader
        self.repository = MarketDataRepository(session)
        self.session = session

    def sync_bars(
        self,
        symbol: str,
        timeframe: Timeframe,
        count: int = 5000,
    ):

        dataframe = self.reader.get_rates(
            symbol=symbol,
            timeframe=timeframe,
            count=count,
        )

        saved_count = self.repository.save_bars(
            symbol=symbol,
            timeframe=timeframe.value,
            dataframe=dataframe,
        )

        self.session.commit()

        return dataframe, saved_count

    def sync_all_bars(
        self,
        symbol: str,
        timeframe: Timeframe,
    ):
        saved_count = 0
        preview_dataframe = None

        for dataframe in self.reader.iter_all_rates(
            symbol=symbol,
            timeframe=timeframe,
        ):
            if preview_dataframe is None:
                preview_dataframe = dataframe.tail(1000).copy()

            saved_count += self.repository.save_bars(
                symbol=symbol,
                timeframe=timeframe.value,
                dataframe=dataframe,
            )

        if preview_dataframe is None:
            raise MT5DataError(
                f"No market data returned for {symbol}"
            )

        self.session.commit()

        return preview_dataframe, saved_count