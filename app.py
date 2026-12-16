

import streamlit as st

st.set_page_config(
    page_title="MINOTRA OPTIONS PRO",
    page_icon="📈",
    layout="wide"
)

st.title("📈 MINOTRA OPTIONS PRO")
st.caption("Indian Options & Cash-Futures Arbitrage Scanner")

st.warning("PAPER TRADING ONLY — No real orders are placed.")

capital = st.number_input(
    "Available capital (₹)",
    min_value=10000,
    value=500000,
    step=10000
)

st.header("1. Cash-Futures Arbitrage")

market = st.selectbox(
    "Market",
    ["Stock Futures", "NIFTY Basket", "BANK NIFTY Basket"]
)

spot = st.number_input("Cash / Basket buy price", min_value=0.0)
future = st.number_input("Futures sell price", min_value=0.0)
quantity = st.number_input("Quantity / Basket units", min_value=1, value=1)
days = st.number_input("Holding days", min_value=1, value=7)
funding_rate = st.number_input(
    "Annual funding rate (%)",
    min_value=0.0,
    value=8.0
)
charges = st.number_input(
    "Total estimated charges and slippage (₹)",
    min_value=0.0,
    value=100.0
)
dividend = st.number_input(
    "Expected dividend / other cash adjustment (₹)",
    min_value=0.0,
    value=0.0
)

if st.button("Calculate Arbitrage"):
    gross = (future - spot) * quantity
    funding = spot * quantity * funding_rate / 100 * days / 365
    net = gross - funding - charges + dividend
    deployed = spot * quantity

    st.subheader("Arbitrage Result")
    st.metric("Gross spread (₹)", f"{gross:,.2f}")
    st.metric("Funding cost (₹)", f"{funding:,.2f}")
    st.metric("Estimated net profit (₹)", f"{net:,.2f}")

    if deployed > 0:
        st.metric(
            "Return on deployed capital",
            f"{net / deployed * 100:.3f}%"
        )
        st.metric(
            "Annualised return",
            f"{net / deployed * 365 / days * 100:.2f}%"
        )

    if net > 0:
        st.success("Positive estimated net return. Verify execution prices and costs.")
    else:
        st.error("No positive estimated net return.")

    if market != "Stock Futures":
        st.info(
            "Index basket results are estimates. Include basket tracking, "
            "rebalancing and execution costs."
        )

st.divider()

st.header("2. Options P&L Calculator")

option_type = st.selectbox(
    "Option position",
    ["Buy CE", "Buy PE", "Sell CE", "Sell PE"]
)

entry = st.number_input("Option entry premium (₹)", min_value=0.0)
exit_price = st.number_input("Expected exit premium (₹)", min_value=0.0)
lots = st.number_input("Number of lots", min_value=1, value=1)
lot_size = st.number_input("Quantity per lot", min_value=1, value=65)
option_charges = st.number_input(
    "Estimated total charges (₹)",
    min_value=0.0,
    value=100.0
)

if st.button("Calculate Options P&L"):
    qty = lots * lot_size

    if option_type.startswith("Buy"):
        pnl = (exit_price - entry) * qty
    else:
        pnl = (entry - exit_price) * qty

    net_pnl = pnl - option_charges

    st.metric("Gross P&L (₹)", f"{pnl:,.2f}")
    st.metric("Estimated net P&L (₹)", f"{net_pnl:,.2f}")

    if net_pnl > 0:
        st.success("Estimated profit")
    else:
        st.error("Estimated loss")

st.divider()

st.header("3. Risk Management")

risk_percent = st.slider(
    "Maximum planned risk per trade (%)",
    min_value=0.25,
    max_value=3.0,
    value=1.0,
    step=0.25
)

risk_amount = capital * risk_percent / 100

st.metric("Maximum planned risk (₹)", f"{risk_amount:,.2f}")

st.warning(
    "This is an educational paper-trading calculator, not a live scanner. "
    "Figures depend on accurate inputs and may exclude additional taxes, "
    "margin requirements and execution risks. Never treat estimates as guaranteed profit."
)

st.caption("MINOTRA OPTIONS PRO | Version 0.2")
