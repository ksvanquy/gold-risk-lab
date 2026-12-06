from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):

    # Application
    app_name: str = "Gold Risk Lab"
    app_env: str = "development"
    debug: bool = True

    # Display
    price_digits: int = Field(
        default=3,
        ge=0,
        le=10,
    )

    # Database
    database_url: str = (
        "sqlite:///./data/gold_risk_lab.db"
    )

    # MT5
    mt5_path: str | None = None
    mt5_login: int | None = None
    mt5_password: str | None = None
    mt5_server: str | None = None

    # Research
    default_symbol: str = "XAUUSDm"
    default_timeframe: str = "M15"

    default_risk_percent: float = Field(
        default=0.5,
        gt=0,
        le=100,
    )

    # Risk limits
    max_risk_percent: float = Field(
        default=2.0,
        gt=0,
        le=100,
    )

    max_margin_usage_percent: float = Field(
        default=50.0,
        gt=0,
        le=100,
    )

    # Market data
    default_bars_count: int = Field(
        default=5000,
        gt=0,
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()