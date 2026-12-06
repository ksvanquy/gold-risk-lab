from decimal import Decimal

import MetaTrader5 as mt5

from src.core.enums import Direction
from src.core.exceptions import RiskCalculationError


class MarginCalculator:

    @staticmethod
    def calculate(
        symbol: str,
        direction: Direction,
        volume: Decimal,
        entry_price: Decimal,
    ) -> Decimal:

        order_type = (
            mt5.ORDER_TYPE_BUY
            if direction == Direction.BUY
            else mt5.ORDER_TYPE_SELL
        )

        margin = mt5.order_calc_margin(
            order_type,
            symbol,
            float(volume),
            float(entry_price),
        )

        if margin is None:
            raise RiskCalculationError(
                f"MT5 margin calculation failed: {mt5.last_error()}"
            )

        if margin < 0:
            raise RiskCalculationError(
                "MT5 returned invalid margin."
            )

        return Decimal(str(margin))

    @staticmethod
    def validate(
        required_margin: Decimal,
        free_margin: Decimal,
        max_usage_percent: Decimal,
    ) -> None:

        if required_margin < 0 or free_margin < 0:
            raise RiskCalculationError(
                "Invalid margin values."
            )

        if not Decimal("0") < max_usage_percent <= Decimal("100"):
            raise RiskCalculationError(
                "Invalid maximum margin usage."
            )

        allowed_margin = (
            free_margin
            * max_usage_percent
            / Decimal("100")
        )

        if required_margin > allowed_margin:
            raise RiskCalculationError(
                "Required margin exceeds configured margin budget."
            )