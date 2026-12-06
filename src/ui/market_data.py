import streamlit as st
import plotly.graph_objects as go


def render_market_data(dataframe, symbol, timeframe):

    st.title("Market Data")

    st.subheader(
        f"{symbol} | {timeframe}"
    )

    if dataframe is None or dataframe.empty:

        st.warning("No market data available.")
        return

    figure = go.Figure(
        data=[
            go.Candlestick(
                x=dataframe["time"],
                open=dataframe["open"],
                high=dataframe["high"],
                low=dataframe["low"],
                close=dataframe["close"],
                name=symbol,
            )
        ]
    )

    figure.update_layout(
        template="plotly_dark",
        height=600,
        xaxis_rangeslider_visible=False,
        margin=dict(l=20, r=20, t=30, b=20),
    )

    st.plotly_chart(
        figure,
        use_container_width=True,
    )

    st.dataframe(
        dataframe.tail(100),
        use_container_width=True,
    )