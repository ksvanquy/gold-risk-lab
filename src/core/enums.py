from enum import Enum


class Direction(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class RiskStatus(str, Enum):
    VALID = "VALID"
    REJECTED = "REJECTED"


class Timeframe(str, Enum):
    M1 = "M1"
    M5 = "M5"
    M15 = "M15"
    M30 = "M30"
    H1 = "H1"
    H4 = "H4"
    D1 = "D1"


class SetupLabel(str, Enum):
    BOS = "BOS"
    CHOCH = "CHOCH"
    ORDER_BLOCK = "ORDER_BLOCK"
    FAIR_VALUE_GAP = "FAIR_VALUE_GAP"
    LIQUIDITY_SWEEP = "LIQUIDITY_SWEEP"
    MANUAL = "MANUAL"