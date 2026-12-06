from config.settings import Settings


def test_price_digits_can_be_configured_from_environment(monkeypatch):
    monkeypatch.setenv("PRICE_DIGITS", "4")

    settings = Settings(_env_file=None)

    assert settings.price_digits == 4


def test_default_symbol_uses_mt5_symbol_from_environment(monkeypatch):
    monkeypatch.setenv("DEFAULT_SYMBOL", "XAUUSDm")

    settings = Settings(_env_file=None)

    assert settings.default_symbol == "XAUUSDm"


def test_default_symbol_fallback_matches_cent_symbol():
    settings = Settings(_env_file=None)

    assert settings.default_symbol == "XAUUSDm"
