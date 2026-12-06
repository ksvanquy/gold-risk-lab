import streamlit as st

from config.settings import settings

from src.infrastructure.database.connection import (
    SessionLocal,
    create_tables,
)

from src.infrastructure.mt5.client import MT5Client

from src.infrastructure.mt5.account_reader import (
    AccountReader,
)

from src.infrastructure.mt5.symbol_reader import (
    SymbolReader,
)

from src.infrastructure.mt5.market_data import (
    MarketDataReader,
)

from src.infrastructure.mt5.trade_history import (
    TradeHistoryReader,
)

from src.services.account_service import AccountService
from src.services.symbol_service import SymbolService
from src.services.market_data_service import MarketDataService

from src.core.enums import Timeframe

from src.ui.dashboard import render_dashboard
from src.ui.live_demo import render_live_demo_panel
from src.ui.market_data import render_market_data
from src.ui.risk_calculator import render_risk_calculator
from src.ui.trade_history import render_trade_history


st.set_page_config(
    page_title=settings.app_name,
    page_icon="📊",
    layout="wide",
)


@st.cache_resource
def initialize_database():

    create_tables()

    return True


@st.cache_resource
def get_mt5_client():

    client = MT5Client()
    client.connect()

    return client


def main():

    initialize_database()

    st.sidebar.title("GOLD RISK LAB")

    page = st.sidebar.radio(
        "Research Modules",
        [
            "Dashboard",
            "Risk Calculator",
            "Market Data",
            "Trade History",
        ],
    )

    st.sidebar.divider()

    refresh_requested = st.sidebar.button(
        "Refresh account and symbol data",
    )

    st.sidebar.caption(
        "Research Only - No Live Trading"
    )

    try:

        client = get_mt5_client()

        account_reader = AccountReader(client)
        symbol_reader = SymbolReader(client)
        market_reader = MarketDataReader(client)
        trade_history_reader = TradeHistoryReader(client)

        with SessionLocal() as session:

            if (
                refresh_requested
                or "account_snapshot" not in st.session_state
                or "symbol_spec" not in st.session_state
            ):
                account_service = AccountService(
                    account_reader,
                    session,
                )

                symbol_service = SymbolService(
                    symbol_reader,
                    session,
                )

                account, _ = account_service.sync_account()

                symbol, _ = symbol_service.sync_symbol(
                    settings.default_symbol,
                )

                st.session_state.account_snapshot = account
                st.session_state.symbol_spec = symbol

            symbol = st.session_state.symbol_spec

            market_service = MarketDataService(
                market_reader,
                session,
            )

            render_live_demo_panel(
                account_reader=account_reader,
                market_reader=market_reader,
                symbol=symbol.symbol,
            )

            account = st.session_state.account_snapshot

            if page == "Dashboard":

                render_dashboard()

            elif page == "Risk Calculator":

                render_risk_calculator(
                    account=account,
                    symbol_spec=symbol,
                    free_margin=account.margin_free,
                )

            elif page == "Market Data":

                timeframe_name = st.selectbox(
                    "Timeframe",
                    [item.value for item in Timeframe],
                    index=2,
                )

                timeframe = Timeframe(timeframe_name)

                count = st.number_input(
                    "Number of bars",
                    min_value=100,
                    max_value=100000,
                    value=settings.default_bars_count,
                    step=100,
                )

                st.caption(
                    "Download all available history ignores this count."
                )

                download_col, sync_col = st.columns(2)

                with download_col:
                    download_all = st.button(
                        "Download all available history",
                        type="primary",
                    )

                with sync_col:
                    sync_recent = st.button(
                        "Synchronize recent bars",
                    )

                if download_all:
                    with st.status(
                        f"Downloading {symbol.symbol} "
                        f"{timeframe.value} history from MT5...",
                        expanded=True,
                    ) as status:
                        dataframe, saved_count = (
                            market_service.sync_all_bars(
                                symbol=symbol.symbol,
                                timeframe=timeframe,
                            )
                        )
                        status.update(
                            label=(
                                f"Saved {saved_count:,} bars; chart preview "
                                f"shows the latest {len(dataframe):,}."
                            ),
                            state="complete",
                            expanded=False,
                        )

                    render_market_data(
                        dataframe,
                        symbol.symbol,
                        timeframe.value,
                    )

                elif sync_recent:

                    dataframe, saved_count = (
                        market_service.sync_bars(
                            symbol=symbol.symbol,
                            timeframe=timeframe,
                            count=int(count),
                        )
                    )

                    st.success(
                        f"Processed {saved_count} bars."
                    )

                    render_market_data(
                        dataframe,
                        symbol.symbol,
                        timeframe.value,
                    )

                else:

                    st.info(
                        "Download full available history or synchronize "
                        "the selected number of recent closed bars."
                    )

            elif page == "Trade History":
                render_trade_history(
                    reader=trade_history_reader,
                    currency=account.currency,
                )

    except Exception as exc:

        st.error(
            f"Application error: {exc}"
        )

        st.info(
            "Check MetaTrader 5 terminal, account connection and symbol configuration."
        )


if __name__ == "__main__":
    main()