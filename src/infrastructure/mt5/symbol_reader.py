from decimal import Decimal

import MetaTrader5 as mt5

from src.core.models import SymbolSpec
from src.core.exceptions import (
    MT5DataError,
    SymbolNotFoundError,
)

from src.infrastructure.mt5.client import MT5Client


class SymbolReader:

    def __init__(self, client: MT5Client):
        self.client = client

    def get_symbol_spec(
        self,
        symbol: str
    ) -> SymbolSpec:

        self.client.ensure_connected()

        info = mt5.symbol_info(symbol)

        if info is None:
            raise SymbolNotFoundError(
                f"Symbol not found: {symbol}"
            )

        if not info.visible:

            if not mt5.symbol_select(symbol, True):
                raise MT5DataError(
                    f"Cannot select symbol: {symbol}"
                )

            info = mt5.symbol_info(symbol)

            if info is None:
                raise MT5DataError(
                    f"Cannot reload symbol: {symbol}"
                )

        required_fields = {
            "trade_contract_size": info.trade_contract_size,
            "point": info.point,
            "trade_tick_size": info.trade_tick_size,
            "volume_min": info.volume_min,
            "volume_max": info.volume_max,
            "volume_step": info.volume_step,
        }

        for name, value in required_fields.items():

            if value is None or value <= 0:
                raise MT5DataError(
                    f"Invalid symbol specification: {name}"
                )

        return SymbolSpec(

            symbol=info.name,

            contract_size=Decimal(
                str(info.trade_contract_size)
            ),

            digits=info.digits,
            point=Decimal(str(info.point)),

            trade_tick_size=Decimal(
                str(info.trade_tick_size)
            ),

            trade_tick_value=Decimal(
                str(info.trade_tick_value)
            ),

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