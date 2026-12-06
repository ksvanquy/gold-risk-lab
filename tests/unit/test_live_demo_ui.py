from streamlit.testing.v1 import AppTest


def test_live_demo_panel_displays_read_only_mt5_data():
    def render_app():
        from datetime import datetime, timezone
        from decimal import Decimal
        from types import SimpleNamespace

        from src.ui.live_demo import render_live_demo_panel

        class FakeAccountReader:
            def get_account_snapshot(self):
                return SimpleNamespace(
                    is_demo=True,
                    equity=Decimal("856.43"),
                    margin_free=Decimal("800.00"),
                    currency="USC",
                )

        class FakeMarketReader:
            def get_current_quote(self, symbol):
                return SimpleNamespace(
                    symbol=symbol,
                    bid=Decimal("3794.123"),
                    ask=Decimal("3794.223"),
                    captured_at=datetime(
                        2026,
                        12,
                        6,
                        tzinfo=timezone.utc,
                    ),
                )

        render_live_demo_panel(
            account_reader=FakeAccountReader(),
            market_reader=FakeMarketReader(),
            symbol="XAUUSDm",
        )

    app = AppTest.from_function(render_app).run()

    assert not app.exception
    assert app.success[0].value == "MT5 Demo connected · read-only"
    assert app.metric[0].value == "3,794.123"
    assert app.metric[1].value == "3,794.223"
    assert app.metric[2].value == "856.43 USC"
    assert app.metric[3].value == "800.00 USC"
