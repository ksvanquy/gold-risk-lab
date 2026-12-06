from decimal import Decimal

from src.core.enums import Direction
from src.core.exceptions import RiskValidationError
from src.core.models import RiskRequest, SymbolSpec


class RiskValidator:

    @staticmethod
    def validate_request(
        request: RiskRequest,
        spec: SymbolSpec,
    ) -> None:

        if request.symbol != spec.symbol:
            raise RiskValidationError(
                "Request symbol does not match symbol specification."
            )

        if request.equity <= 0:
            raise RiskValidationError(
                "Equity must be positive."
            )

        if request.risk_percent <= 0:
            raise RiskValidationError(
                "Risk percentage must be positive."
            )

        if request.direction == Direction.BUY:

            if request.stop_loss >= request.entry_price:
                raise RiskValidationError(
                    "BUY requires Stop Loss below Entry."
                )

            if (
                request.take_profit is not None
                and request.take_profit <= request.entry_price
            ):
                raise RiskValidationError(
                    "BUY requires Take Profit above Entry."
                )

        elif request.direction == Direction.SELL:

            if request.stop_loss <= request.entry_price:
                raise RiskValidationError(
                    "SELL requires Stop Loss above Entry."
                )

            if (
                request.take_profit is not None
                and request.take_profit >= request.entry_price
            ):
                raise RiskValidationError(
                    "SELL requires Take Profit below Entry."
                )

        else:
            raise RiskValidationError(
                "Unsupported trading direction."
            )

        if spec.volume_min <= 0:
            raise RiskValidationError(
                "Invalid broker minimum volume."
            )

        if spec.volume_step <= 0:
            raise RiskValidationError(
                "Invalid broker volume step."
            )

        if spec.volume_max < spec.volume_min:
            raise RiskValidationError(
                "Invalid broker volume range."
            )

        if (
            request.entry_price
            <= 0
            or request.stop_loss
            <= 0
        ):
            raise RiskValidationError(
                "Invalid price."
            )

    @staticmethod
    def validate_risk_limit(
        risk_percent: Decimal,
        max_risk_percent: Decimal,
    ) -> None:

        if risk_percent > max_risk_percent:
            raise RiskValidationError(
                "Risk percentage exceeds configured limit."
            )