from decimal import Decimal, ROUND_FLOOR

from src.core.exceptions import RiskCalculationError
from src.core.models import SymbolSpec


class PositionSizer:

    @staticmethod
    def normalize_volume(
        raw_volume: Decimal,
        spec: SymbolSpec,
    ) -> Decimal:

        if raw_volume <= 0:
            raise RiskCalculationError(
                "Raw volume must be positive."
            )

        if spec.volume_step <= 0:
            raise RiskCalculationError(
                "Invalid volume step."
            )

        if spec.volume_min <= 0 or spec.volume_max < spec.volume_min:
            raise RiskCalculationError(
                "Invalid broker volume range."
            )

        if raw_volume < spec.volume_min:
            volume = spec.volume_min
        else:
            steps = (
                (raw_volume - spec.volume_min)
                / spec.volume_step
            ).to_integral_value(
                rounding=ROUND_FLOOR
            )

            volume = spec.volume_min + steps * spec.volume_step

        if volume > spec.volume_max:
            raise RiskCalculationError(
                "Calculated volume exceeds broker maximum."
            )

        return volume