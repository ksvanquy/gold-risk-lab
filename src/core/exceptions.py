class GoldRiskLabError(Exception):
    """Base exception."""


class MT5ConnectionError(GoldRiskLabError):
    """MT5 connection error."""


class MT5DataError(GoldRiskLabError):
    """MT5 data retrieval error."""


class SymbolNotFoundError(GoldRiskLabError):
    """Symbol does not exist."""


class RiskCalculationError(GoldRiskLabError):
    """Risk calculation error."""


class RiskValidationError(GoldRiskLabError):
    """Risk validation error."""


class DatabaseError(GoldRiskLabError):
    """Database operation error."""