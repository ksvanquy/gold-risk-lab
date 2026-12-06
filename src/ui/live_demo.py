import streamlit as st

from config.settings import settings

from src.core.exceptions import MT5ConnectionError, MT5DataError
from src.infrastructure.mt5.account_reader import AccountReader
from src.infrastructure.mt5.market_data import MarketDataReader


@st.fragment(run_every="5s")
def render_live_demo_panel(
    account_reader: AccountReader,
    market_reader: MarketDataReader,
    symbol: str,
) -> None:
    try:
        account = account_reader.get_account_snapshot()
        st.session_state.account_snapshot = account
        quote = market_reader.get_current_quote(symbol)
    except (MT5ConnectionError, MT5DataError) as exc:
        st.error(f"Live MT5 refresh failed: {exc}")
        return

    with st.container(border=True):
        if account.is_demo:
            st.success("MT5 Demo connected · read-only")
        else:
            st.warning("MT5 non-demo account connected · read-only")

        bid, ask, equity, free_margin = st.columns(4)

        bid.metric(
            f"{quote.symbol} Bid",
            f"{quote.bid:,.{settings.price_digits}f}",
        )
        ask.metric(
            f"{quote.symbol} Ask",
            f"{quote.ask:,.{settings.price_digits}f}",
        )
        equity.metric(
            "Equity",
            f"{account.equity:,.2f} {account.currency}",
        )
        free_margin.metric(
            "Free margin",
            f"{account.margin_free:,.2f} {account.currency}",
        )

        st.caption(
            f"Read-only · refreshes every 5 seconds · "
            f"updated {quote.captured_at:%Y-%m-%d %H:%M:%S} UTC"
        )
