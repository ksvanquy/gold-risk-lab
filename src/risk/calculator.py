from datetime import datetime, timezone
from decimal import Decimal

import MetaTrader5 as mt5

from config.settings import settings

from src.core.enums import (
    Direction,
    RiskStatus,
)

from src.core.models import (
    RiskRequest,
    RiskResult,
    SymbolSpec,
)

from src.core.exceptions import (
    RiskCalculationError,
)

from src.risk.position_sizing import PositionSizer
from src.risk.validator import RiskValidator
from src.risk.margin import MarginCalculator


class RiskCalculator:

    def __init__(self):

        self.sizer = PositionSizer()
        self.validator = RiskValidator()
        self.margin_calculator = MarginCalculator()

    @staticmethod
    def _get_order_type(direction: Direction):

        if direction == Direction.BUY:
            return mt5.ORDER_TYPE_BUY

        return mt5.ORDER_TYPE_SELL

    @staticmethod
    def _calculate_profit(
        symbol: str,
        direction: Direction,
        volume: Decimal,
        entry: Decimal,
        exit_price: Decimal,
    ) -> Decimal:

        order_type = RiskCalculator._get_order_type(
            direction
        )

        profit = mt5.order_calc_profit(
            order_type,
            symbol,
            float(volume),
            float(entry),
            float(exit_price),
        )

        if profit is None:
            raise RiskCalculationError(
                f"MT5 profit calculation failed: {mt5.last_error()}"
            )

        return Decimal(str(profit))

    def calculate(
        self,
        request: RiskRequest,
        spec: SymbolSpec,
        free_margin: Decimal | None = None,
    ) -> RiskResult:

        self.validator.validate_request(
            request,
            spec,
        )

        self.validator.validate_risk_limit(
            request.risk_percent,
            Decimal(str(settings.max_risk_percent)),
        )

        risk_amount = (
            request.equity
            * request.risk_percent
            / Decimal("100")
        )

        stop_distance = abs(
            request.entry_price - request.stop_loss
        )

        # Step 1: Calculate loss for 1 lot.
        one_lot_profit = self._calculate_profit(
            symbol=request.symbol,
            direction=request.direction,
            volume=Decimal("1"),
            entry=request.entry_price,
            exit_price=request.stop_loss,
        )

        if one_lot_profit >= 0:
            raise RiskCalculationError(
                "Stop Loss calculation did not return a loss."
            )

        loss_per_lot = abs(one_lot_profit)

        if loss_per_lot <= 0:
            raise RiskCalculationError(
                "Invalid loss per lot."
            )

        # Step 2: Calculate raw lot.
        raw_volume = risk_amount / loss_per_lot

        # Step 3: Normalize volume.
        final_volume = self.sizer.normalize_volume(
            raw_volume,
            spec,
        )

        # Step 4: Recalculate estimated loss.
        estimated_profit = self._calculate_profit(
            symbol=request.symbol,
            direction=request.direction,
            volume=final_volume,
            entry=request.entry_price,
            exit_price=request.stop_loss,
        )

        estimated_loss = abs(estimated_profit)

        # Protect against rounding or broker calculation differences.
        while estimated_loss > risk_amount:

            final_volume -= spec.volume_step

            if final_volume < spec.volume_min:
                raise RiskCalculationError(
                    "Minimum volume exceeds risk budget."
                )

            estimated_profit = self._calculate_profit(
                symbol=request.symbol,
                direction=request.direction,
                volume=final_volume,
                entry=request.entry_price,
                exit_price=request.stop_loss,
            )

            estimated_loss = abs(estimated_profit)

        # Step 5: Calculate margin.
        estimated_margin = self.margin_calculator.calculate(
            symbol=request.symbol,
            direction=request.direction,
            volume=final_volume,
            entry_price=request.entry_price,
        )

        if free_margin is not None:

            self.margin_calculator.validate(
                required_margin=estimated_margin,
                free_margin=free_margin,
                max_usage_percent=Decimal(
                    str(settings.max_margin_usage_percent)
                ),
            )

        # Step 6: Calculate R:R.
        rr = None

        if request.take_profit is not None:

            tp_profit = self._calculate_profit(
                symbol=request.symbol,
                direction=request.direction,
                volume=final_volume,
                entry=request.entry_price,
                exit_price=request.take_profit,
            )

            if tp_profit <= 0:
                raise RiskCalculationError(
                    "Take Profit does not produce positive profit."
                )

            rr = tp_profit / estimated_loss

        return RiskResult(
            status=RiskStatus.VALID,

            risk_amount=risk_amount,
            stop_distance=stop_distance,

            loss_per_lot=loss_per_lot,

            raw_volume=raw_volume,
            final_volume=final_volume,

            estimated_loss=estimated_loss,
            estimated_margin=estimated_margin,

            reward_risk_ratio=rr,

            rejection_reasons=[],

            created_at=datetime.now(timezone.utc),
        )