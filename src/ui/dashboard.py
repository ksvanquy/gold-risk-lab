import streamlit as st

from config.settings import settings


def render_dashboard():

    st.title("Gold Risk Lab")

    st.caption(
        f"Quantitative Research Platform | {settings.default_symbol}"
    )

    if "account_snapshot" not in st.session_state:
        st.info(
            "Connect MetaTrader 5 to load account information."
        )
        return

    account = st.session_state.account_snapshot

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Balance",
        f"{account.balance:,.2f} {account.currency}",
    )

    c2.metric(
        "Equity",
        f"{account.equity:,.2f} {account.currency}",
    )

    c3.metric(
        "Free Margin",
        f"{account.margin_free:,.2f} {account.currency}",
    )

    st.divider()

    st.subheader("Account Information")

    st.write({
        "Login": account.login,
        "Server": account.server,
        "Currency": account.currency,
        "Leverage": f"1:{account.leverage}",
        "Captured at": account.captured_at.isoformat(),
    })