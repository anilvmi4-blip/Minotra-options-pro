
import streamlit as st

st.set_page_config(
    page_title="MINOTRA OPTIONS PRO",
    page_icon="📈",
    layout="wide"
)

st.title("📈 MINOTRA OPTIONS PRO")
st.caption("Indian Options & Cash-Futures Arbitrage Scanner")

st.warning("PAPER TRADING ONLY — No real orders are placed.")

st.header("Trading Configuration")

capital = st.number_input(
    "Available arbitrage capital (₹)",
    min_value=10000,
    value=500000,
    step=10000
)

market = st.selectbox(
    "Select market",
    ["NIFTY", "BANK NIFTY", "Stock Futures"]
)

strategy = st.selectbox(
    "Strategy",
    [
        "Options Buying - CE",
        "Options Buying - PE",
        "Options Selling - CE",
        "Options Selling - PE",
        "Cash-Futures Arbitrage"
    ]
)

st.header("Manual Trade Analysis")

entry = st.number_input("Entry price", min_value=0.0)
exit_price = st.number_input("Expected exit price", min_value=0.0)
quantity = st.number_input("Quantity", min_value=1, value=1)

if st.button("Calculate Paper Trade"):
    gross = (exit_price - entry) * quantity
    st.metric("Gross profit / loss", f"₹{gross:,.2f}")
    st.info("Charges, taxes and slippage are not included yet.")

st.header("Capital & Risk")

risk_percent = st.slider(
    "Maximum planned risk (%)",
    min_value=0.5,
    max_value=3.0,
    value=1.0,
    step=0.5
)

st.metric(
    "Planned risk limit",
    f"₹{capital * risk_percent / 100:,.2f}"
)

st.header("Development Roadmap")
st.write("✅ Zerodha app registered")
st.write("✅ Kite Connect subscription active")
st.write("🔄 Live market data integration")
st.write("🔄 Cash-futures arbitrage scanner")
st.write("🔄 Paper trading journal")

st.caption("MINOTRA OPTIONS PRO | Version 0.1")
