from streamlit.testing.v1 import AppTest


def test_price_inputs_follow_configured_precision(monkeypatch):
    from config.settings import settings

    monkeypatch.setattr(settings, "price_digits", 4)

    def render_app():
        from decimal import Decimal
        from types import SimpleNamespace

        from src.core.models import SymbolSpec
        from src.ui.risk_calculator import render_risk_calculator

        spec = SymbolSpec(
            symbol="XAUUSDm",
            contract_size=Decimal("100"),
            digits=3,
            point=Decimal("0.001"),
            trade_tick_size=Decimal("0.001"),
            trade_tick_value=Decimal("0.1"),
            trade_tick_value_profit=Decimal("0.1"),
            trade_tick_value_loss=Decimal("0.1"),
            volume_min=Decimal("0.01"),
            volume_max=Decimal("200"),
            volume_step=Decimal("0.01"),
            currency_base="XAU",
            currency_profit="USD",
            currency_margin="XAU",
        )

        render_risk_calculator(
            account=SimpleNamespace(equity=Decimal("856.43")),
            symbol_spec=spec,
            free_margin=Decimal("856.43"),
        )

    app = AppTest.from_function(render_app).run()

    assert not app.exception

    price_inputs = app.number_input[2:]

    assert len(price_inputs) == 3
    assert all(widget.proto.format == "%.4f" for widget in price_inputs)
    assert all(widget.proto.step == 0.001 for widget in price_inputs)
