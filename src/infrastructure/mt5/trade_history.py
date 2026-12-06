from datetime import datetime, timezone

import MetaTrader5 as mt5
import pandas as pd

from src.core.exceptions import MT5DataError
from src.infrastructure.mt5.client import MT5Client


DEAL_COLUMNS = (
    "ticket",
    "order",
    "time",
    "time_msc",
    "type",
    "entry",
    "magic",
    "position_id",
    "reason",
    "volume",
    "price",
    "commission",
    "swap",
    "profit",
    "fee",
    "symbol",
    "comment",
    "external_id",
)

ORDER_COLUMNS = (
    "ticket",
    "time_setup",
    "time_setup_msc",
    "time_done",
    "time_done_msc",
    "time_expiration",
    "type",
    "type_time",
    "type_filling",
    "state",
    "magic",
    "position_id",
    "position_by_id",
    "reason",
    "volume_initial",
    "volume_current",
    "price_open",
    "sl",
    "tp",
    "price_current",
    "price_stoplimit",
    "symbol",
    "comment",
    "external_id",
)

DEAL_LABELS = {
    "type": {
        mt5.DEAL_TYPE_BUY: "BUY",
        mt5.DEAL_TYPE_SELL: "SELL",
        mt5.DEAL_TYPE_BALANCE: "BALANCE",
        mt5.DEAL_TYPE_CREDIT: "CREDIT",
        mt5.DEAL_TYPE_CHARGE: "CHARGE",
        mt5.DEAL_TYPE_CORRECTION: "CORRECTION",
        mt5.DEAL_TYPE_BONUS: "BONUS",
        mt5.DEAL_TYPE_COMMISSION: "COMMISSION",
        mt5.DEAL_TYPE_COMMISSION_DAILY: "COMMISSION_DAILY",
        mt5.DEAL_TYPE_COMMISSION_MONTHLY: "COMMISSION_MONTHLY",
        mt5.DEAL_TYPE_COMMISSION_AGENT_DAILY: "COMMISSION_AGENT_DAILY",
        mt5.DEAL_TYPE_COMMISSION_AGENT_MONTHLY: "COMMISSION_AGENT_MONTHLY",
        mt5.DEAL_TYPE_INTEREST: "INTEREST",
        mt5.DEAL_TYPE_BUY_CANCELED: "BUY_CANCELED",
        mt5.DEAL_TYPE_SELL_CANCELED: "SELL_CANCELED",
        mt5.DEAL_DIVIDEND: "DIVIDEND",
        mt5.DEAL_DIVIDEND_FRANKED: "DIVIDEND_FRANKED",
        mt5.DEAL_TAX: "TAX",
    },
    "entry": {
        mt5.DEAL_ENTRY_IN: "IN",
        mt5.DEAL_ENTRY_OUT: "OUT",
        mt5.DEAL_ENTRY_INOUT: "INOUT",
        mt5.DEAL_ENTRY_OUT_BY: "OUT_BY",
    },
    "reason": {
        mt5.DEAL_REASON_CLIENT: "CLIENT",
        mt5.DEAL_REASON_MOBILE: "MOBILE",
        mt5.DEAL_REASON_WEB: "WEB",
        mt5.DEAL_REASON_EXPERT: "EXPERT",
        mt5.DEAL_REASON_SL: "SL",
        mt5.DEAL_REASON_TP: "TP",
        mt5.DEAL_REASON_SO: "SO",
        mt5.DEAL_REASON_ROLLOVER: "ROLLOVER",
        mt5.DEAL_REASON_VMARGIN: "VMARGIN",
        mt5.DEAL_REASON_SPLIT: "SPLIT",
    },
}

ORDER_LABELS = {
    "type": {
        mt5.ORDER_TYPE_BUY: "BUY",
        mt5.ORDER_TYPE_SELL: "SELL",
        mt5.ORDER_TYPE_BUY_LIMIT: "BUY_LIMIT",
        mt5.ORDER_TYPE_SELL_LIMIT: "SELL_LIMIT",
        mt5.ORDER_TYPE_BUY_STOP: "BUY_STOP",
        mt5.ORDER_TYPE_SELL_STOP: "SELL_STOP",
        mt5.ORDER_TYPE_BUY_STOP_LIMIT: "BUY_STOP_LIMIT",
        mt5.ORDER_TYPE_SELL_STOP_LIMIT: "SELL_STOP_LIMIT",
        mt5.ORDER_TYPE_CLOSE_BY: "CLOSE_BY",
    },
    "type_time": {
        mt5.ORDER_TIME_GTC: "GTC",
        mt5.ORDER_TIME_DAY: "DAY",
        mt5.ORDER_TIME_SPECIFIED: "SPECIFIED",
        mt5.ORDER_TIME_SPECIFIED_DAY: "SPECIFIED_DAY",
    },
    "type_filling": {
        mt5.ORDER_FILLING_FOK: "FOK",
        mt5.ORDER_FILLING_IOC: "IOC",
        mt5.ORDER_FILLING_RETURN: "RETURN",
        mt5.ORDER_FILLING_BOC: "BOC",
    },
    "state": {
        mt5.ORDER_STATE_STARTED: "STARTED",
        mt5.ORDER_STATE_PLACED: "PLACED",
        mt5.ORDER_STATE_CANCELED: "CANCELED",
        mt5.ORDER_STATE_PARTIAL: "PARTIAL",
        mt5.ORDER_STATE_FILLED: "FILLED",
        mt5.ORDER_STATE_REJECTED: "REJECTED",
        mt5.ORDER_STATE_EXPIRED: "EXPIRED",
        mt5.ORDER_STATE_REQUEST_ADD: "REQUEST_ADD",
        mt5.ORDER_STATE_REQUEST_MODIFY: "REQUEST_MODIFY",
        mt5.ORDER_STATE_REQUEST_CANCEL: "REQUEST_CANCEL",
    },
    "reason": {
        mt5.ORDER_REASON_CLIENT: "CLIENT",
        mt5.ORDER_REASON_MOBILE: "MOBILE",
        mt5.ORDER_REASON_WEB: "WEB",
        mt5.ORDER_REASON_EXPERT: "EXPERT",
        mt5.ORDER_REASON_SL: "SL",
        mt5.ORDER_REASON_TP: "TP",
        mt5.ORDER_REASON_SO: "SO",
    },
}


class TradeHistoryReader:

    def __init__(self, client: MT5Client):
        self.client = client

    def get_deals(
        self,
        date_from: datetime,
        date_to: datetime,
    ) -> pd.DataFrame:
        self.client.ensure_connected()
        date_from, date_to = self._validate_range(date_from, date_to)

        deals = mt5.history_deals_get(date_from, date_to)
        if deals is None:
            raise MT5DataError(
                f"Cannot retrieve deal history: {mt5.last_error()}"
            )

        return self._normalize_history(
            deals,
            columns=DEAL_COLUMNS,
            time_columns=("time",),
            labels=DEAL_LABELS,
            sort_column="time",
        )

    def get_orders(
        self,
        date_from: datetime,
        date_to: datetime,
    ) -> pd.DataFrame:
        self.client.ensure_connected()
        date_from, date_to = self._validate_range(date_from, date_to)

        orders = mt5.history_orders_get(date_from, date_to)
        if orders is None:
            raise MT5DataError(
                f"Cannot retrieve order history: {mt5.last_error()}"
            )

        return self._normalize_history(
            orders,
            columns=ORDER_COLUMNS,
            time_columns=(
                "time_setup",
                "time_done",
                "time_expiration",
            ),
            labels=ORDER_LABELS,
            sort_column="time_setup",
        )

    @staticmethod
    def _validate_range(
        date_from: datetime,
        date_to: datetime,
    ) -> tuple[datetime, datetime]:
        if (
            date_from.tzinfo is None
            or date_from.utcoffset() is None
            or date_to.tzinfo is None
            or date_to.utcoffset() is None
        ):
            raise ValueError("History date range must be timezone-aware.")

        start_utc = date_from.astimezone(timezone.utc)
        end_utc = date_to.astimezone(timezone.utc)
        if start_utc > end_utc:
            raise ValueError("History start date must not be after end date.")

        return start_utc, end_utc

    @staticmethod
    def _normalize_history(
        records,
        columns: tuple[str, ...],
        time_columns: tuple[str, ...],
        labels: dict[str, dict[int, str]],
        sort_column: str,
    ) -> pd.DataFrame:
        rows = [
            record._asdict() if hasattr(record, "_asdict") else record
            for record in records
        ]
        dataframe = pd.DataFrame.from_records(rows)

        if dataframe.empty:
            return pd.DataFrame(columns=columns)

        ordered_columns = [
            column for column in columns if column in dataframe.columns
        ]
        ordered_columns.extend(
            column
            for column in dataframe.columns
            if column not in ordered_columns
        )
        dataframe = dataframe.reindex(columns=ordered_columns)

        for column in time_columns:
            if column not in dataframe:
                continue
            timestamps = pd.to_numeric(dataframe[column], errors="coerce")
            dataframe[column] = pd.to_datetime(
                timestamps.where(timestamps > 0),
                unit="s",
                utc=True,
            )

        for column, value_labels in labels.items():
            if column in dataframe:
                dataframe[column] = dataframe[column].map(
                    lambda value: value_labels.get(value, value)
                )

        if sort_column in dataframe:
            dataframe = dataframe.sort_values(
                sort_column,
                ascending=False,
                na_position="last",
            )

        return dataframe.reset_index(drop=True)
