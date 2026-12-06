from datetime import datetime, time, timedelta, timezone

import streamlit as st

from src.core.exceptions import MT5ConnectionError, MT5DataError
from src.infrastructure.mt5.trade_history import TradeHistoryReader


def render_trade_history(
    reader: TradeHistoryReader,
    currency: str,
) -> None:
    st.title("MT5 trade history")
    st.caption(
        "Read-only history from the connected MT5 account. "
        "All times are UTC; monetary amounts use the account currency."
    )

    today_utc = datetime.now(timezone.utc).date()
    default_start = today_utc - timedelta(days=30)

    with st.form("trade_history_form"):
        start_column, end_column = st.columns(2)
        with start_column:
            start_date = st.date_input(
                "Start date (UTC)",
                value=default_start,
                max_value=today_utc,
                key="trade_history_start_date",
            )
        with end_column:
            end_date = st.date_input(
                "End date (UTC)",
                value=today_utc,
                max_value=today_utc,
                key="trade_history_end_date",
            )

        submitted = st.form_submit_button(
            "Load Deals and Orders",
            type="primary",
            key="load_trade_history",
        )

    if submitted:
        if start_date > end_date:
            st.session_state["trade_history_result"] = None
            st.error("Start date must be on or before end date.")
            return

        range_start = datetime.combine(
            start_date,
            time.min,
            tzinfo=timezone.utc,
        )
        range_end = datetime.combine(
            end_date + timedelta(days=1),
            time.min,
            tzinfo=timezone.utc,
        ) - timedelta(microseconds=1)

        try:
            with st.spinner("Reading account history from MT5..."):
                deals = reader.get_deals(range_start, range_end)
                orders = reader.get_orders(range_start, range_end)
        except (MT5ConnectionError, MT5DataError) as exc:
            st.session_state["trade_history_result"] = None
            st.error(f"Cannot load MT5 trade history: {exc}")
            return

        st.session_state["trade_history_result"] = {
            "start_date": start_date,
            "end_date": end_date,
            "deals": deals,
            "orders": orders,
        }

    result = st.session_state.get("trade_history_result")
    if result is None:
        st.info("Choose a date range and load history to view account activity.")
        return

    st.caption(
        f"Loaded {result['start_date']} to {result['end_date']} UTC · "
        "history availability depends on the MT5 terminal and broker."
    )

    deals = result["deals"]
    orders = result["orders"]
    deals_column, orders_column = st.columns(2)
    deals_column.metric("Deals", f"{len(deals):,}")
    orders_column.metric("Orders", f"{len(orders):,}")

    selected_history = st.segmented_control(
        "History type",
        options=("Deals", "Orders"),
        default="Deals",
        key="trade_history_type",
    )

    if selected_history == "Orders":
        if orders.empty:
            st.info("No orders found in the selected date range.")
        else:
            st.dataframe(
                orders,
                hide_index=True,
                alt="Orders from the selected MT5 account history",
            )
    elif deals.empty:
        st.info("No deals found in the selected date range.")
    else:
        st.dataframe(
            deals,
            hide_index=True,
            alt="Deals from the selected MT5 account history",
        )

    st.caption(
        f"Profit, commission, swap and fee values are in {currency}."
    )
