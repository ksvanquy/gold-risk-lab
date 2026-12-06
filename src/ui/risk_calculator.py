from decimal import Decimal

import streamlit as st

from config.settings import settings

from src.core.enums import Direction
from src.core.models import RiskRequest

from src.risk.calculator import RiskCalculator


def render_risk_calculator(
    account,
    symbol_spec,
    free_margin,
):

    st.title("Risk Calculator")

    price_format = f"%.{settings.price_digits}f"
    precision_step = Decimal(1).scaleb(-settings.price_digits)
    price_step = float(
        max(symbol_spec.trade_tick_size, precision_step)
    )

    with st.form("risk_calculator_form"):

        direction = st.selectbox(
            "Direction",
            ["BUY", "SELL"],
        )

        equity = st.number_input(
            "Equity",
            min_value=0.01,
            value=float(account.equity),
            step=100.0,
        )

        risk_percent = st.number_input(
            "Risk (%)",
            min_value=0.01,
            max_value=2.0,
            value=0.5,
            step=0.25,
        )

        entry_price = st.number_input(
            "Entry Price",
            min_value=price_step,
            value=4200.0,
            step=price_step,
            format=price_format,
        )

        stop_loss = st.number_input(
            "Stop Loss",
            min_value=price_step,
            value=4195.0,
            step=price_step,
            format=price_format,
        )

        use_tp = st.checkbox(
            "Use Take Profit",
            value=True,
        )

        take_profit = None

        if use_tp:

            take_profit = st.number_input(
                "Take Profit",
                min_value=price_step,
                value=4210.0,
                step=price_step,
                format=price_format,
            )

        submitted = st.form_submit_button(
            "Calculate Risk",
            type="primary",
        )

    if not submitted:
        return

    try:

        request = RiskRequest(
            symbol=symbol_spec.symbol,

            direction=Direction(direction),

            equity=Decimal(str(equity)),

            risk_percent=Decimal(
                str(risk_percent)
            ),

            entry_price=Decimal(
                str(entry_price)
            ),

            stop_loss=Decimal(
                str(stop_loss)
            ),

            take_profit=(
                Decimal(str(take_profit))
                if take_profit is not None
                else None
            ),
        )

        calculator = RiskCalculator()

        result = calculator.calculate(
            request=request,
            spec=symbol_spec,
            free_margin=free_margin,
        )

        st.session_state.last_risk_result = result

        st.success("Risk calculation completed.")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            f"Risk Amount ({account.currency})",
            f"{result.risk_amount:,.2f} {account.currency}",
        )

        c2.metric(
            "Final Lot",
            f"{result.final_volume}",
        )

        c3.metric(
            f"Estimated Loss ({account.currency})",
            f"{result.estimated_loss:,.2f} {account.currency}",
        )

        st.write({
            "Stop Distance": (
                f"{result.stop_distance:.{settings.price_digits}f}"
            ),
            "Raw Volume": str(result.raw_volume),
            "Margin": (
                f"{result.estimated_margin:,.2f} {account.currency}"
                if result.estimated_margin is not None
                else None
            ),
            "Reward/Risk": str(result.reward_risk_ratio),
        })

    except Exception as exc:

        st.error(
            f"Risk calculation failed: {exc}"
        )