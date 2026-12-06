from datetime import datetime, timezone

from streamlit.testing.v1 import AppTest


def test_trade_history_loads_both_data_sets_and_displays_selection():
    def render_app():
        from datetime import datetime, timezone

        import pandas as pd

        from src.ui.trade_history import render_trade_history

        class FakeReader:
            def get_deals(self, date_from, date_to):
                return pd.DataFrame(
                    {
                        "ticket": [101],
                        "time": [
                            datetime(2026, 12, 6, tzinfo=timezone.utc)
                        ],
                        "symbol": ["XAUUSDm"],
                        "profit": [12.5],
                    }
                )

            def get_orders(self, date_from, date_to):
                return pd.DataFrame(
                    {
                        "ticket": [201],
                        "time_setup": [
                            datetime(2026, 12, 6, tzinfo=timezone.utc)
                        ],
                        "symbol": ["XAUUSDm"],
                        "state": ["FILLED"],
                    }
                )

        render_trade_history(FakeReader(), currency="USC")

    app = AppTest.from_function(render_app).run()
    assert not app.exception
    assert not app.dataframe

    app.button(key="load_trade_history").click().run()

    assert not app.exception
    assert len(app.dataframe) == 1
    assert app.dataframe[0].value.loc[0, "ticket"] == 101
    assert app.metric[0].value == "1"
    assert app.metric[1].value == "1"

    app.segmented_control(key="trade_history_type").set_value("Orders").run()

    assert not app.exception
    assert app.dataframe[0].value.loc[0, "ticket"] == 201
