


import streamlit as st

st.set_page_config(
    page_title="MINOTRA OPTIONS PRO",
    page_icon="📈",
    layout="wide"
)

st.title("📈 MINOTRA OPTIONS PRO")
st.caption("Indian Options & Cash-Futures Arbitrage Calculator | Version 0.3")

st.warning(
    "PAPER TRADING ONLY. No live market data or real orders. "
    "All prices, margin and charges must be verified independently."
)

capital = st.number_input(
    "Available trading capital (₹)",
    min_value=10000.0,
    value=500000.0,
    step=10000.0
)

tab1, tab2, tab3 = st.tabs([
    "Cash-Futures Arbitrage",
    "Options P&L",
    "Risk Management"
])

# --------------------------------------------------
# 1. CASH-FUTURES ARBITRAGE
# --------------------------------------------------

with tab1:
    st.header("Cash-Futures Arbitrage")

    market = st.selectbox(
        "Market",
        [
            "Stock Futures",
            "NIFTY Basket",
            "BANK NIFTY Basket"
        ]
    )

    spot = st.number_input(
        "Cash / basket value per unit (₹)",
        min_value=0.0,
        value=1000.0
    )

    future = st.number_input(
        "Equivalent futures sell value per unit (₹)",
        min_value=0.0,
        value=1010.0
    )

    quantity = st.number_input(
        "Quantity / basket units",
        min_value=1,
        value=1
    )

    days = st.number_input(
        "Expected holding days",
        min_value=1,
        value=7
    )

    funding_rate = st.number_input(
        "Annual funding rate (%)",
        min_value=0.0,
        value=8.0,
        step=0.25
    )

    margin_percent = st.number_input(
        "Estimated futures margin required (%)",
        min_value=0.0,
        max_value=100.0,
        value=20.0,
        step=1.0
    )

    charges = st.number_input(
        "Total estimated round-trip charges and slippage (₹)",
        min_value=0.0,
        value=200.0
    )

    dividend = st.number_input(
        "Expected total dividend / cash adjustment (₹)",
        min_value=0.0,
        value=0.0
    )

    calculate = st.button(
        "Calculate Arbitrage",
        type="primary"
    )

    if calculate:
        if spot <= 0 or future <= 0:
            st.error("Enter valid cash and futures prices.")

        elif future <= spot:
            st.error(
                "Futures price is not above cash price. "
                "This is not a positive cash-and-carry spread."
            )

        else:
            cash_value = spot * quantity
            futures_value = future * quantity

            gross = (future - spot) * quantity

            funding = (
                cash_value
                * funding_rate / 100
                * days / 365
            )

            futures_margin = (
                futures_value * margin_percent / 100
            )

            total_capital = cash_value + futures_margin

            net = gross - funding - charges + dividend

            st.subheader("Arbitrage Results")

            col1, col2 = st.columns(2)

            col1.metric("Gross spread", f"₹{gross:,.2f}")
            col2.metric("Funding cost", f"₹{funding:,.2f}")

            col1.metric(
                "Estimated futures margin",
                f"₹{futures_margin:,.2f}"
            )

            col2.metric(
                "Total capital required",
                f"₹{total_capital:,.2f}"
            )

            st.metric(
                "Estimated net profit",
                f"₹{net:,.2f}"
            )

            if total_capital > 0:
                roi = net / total_capital * 100

                annualised = (
                    ((1 + roi / 100) ** (365 / days) - 1) * 100
                    if roi > -100 else -100
                )

                st.metric(
                    "Return on total capital",
                    f"{roi:.3f}%"
                )

                st.metric(
                    "Indicative annualised return",
                    f"{annualised:.2f}%"
                )

            if total_capital > capital:
                st.error(
                    "Capital requirement exceeds your available "
                    "capital. Do not treat this trade as feasible."
                )

            elif net > 0:
                st.success(
                    "Positive estimated return. Verify all prices, "
                    "charges, margin and execution risks."
                )

            else:
                st.error("Estimated net return is not positive.")

            if market == "Stock Futures":
                st.warning(
                    "Stock futures may involve physical settlement "
                    "at expiry. Verify delivery obligations, margins, "
                    "expiry rules and broker requirements."
                )
            else:
                st.warning(
                    "Index basket calculations are estimates. "
                    "Include constituent weights, tracking error, "
                    "rebalancing and execution costs."
                )

            st.info(
                "The margin percentage is an estimate entered by you. "
                "Actual broker margin can change. Total capital here "
                "includes cash purchase value plus estimated futures "
                "margin; it is not a broker margin quote."
            )

# --------------------------------------------------
# 2. OPTIONS P&L
# --------------------------------------------------

with tab2:
    st.header("Options P&L Calculator")

    option_type = st.selectbox(
        "Option position",
        ["Buy CE", "Buy PE", "Sell CE", "Sell PE"]
    )

    entry = st.number_input(
        "Option entry premium (₹)",
        min_value=0.0,
        value=100.0
    )

    exit_price = st.number_input(
        "Expected exit premium (₹)",
        min_value=0.0,
        value=120.0
    )

    lots = st.number_input(
        "Number of lots",
        min_value=1,
        value=1
    )

    lot_size = st.number_input(
        "Quantity per lot - verify current exchange lot size",
        min_value=1,
        value=65
    )

    option_charges = st.number_input(
        "Total estimated round-trip charges (₹)",
        min_value=0.0,
        value=100.0
    )

    if st.button("Calculate Options P&L", type="primary"):
        qty = lots * lot_size

        if entry <= 0:
            st.error("Enter a valid entry premium.")
        else:
            if option_type.startswith("Buy"):
                gross_pnl = (exit_price - entry) * qty
            else:
                gross_pnl = (entry - exit_price) * qty

            net_pnl = gross_pnl - option_charges

            st.metric("Total quantity", f"{qty:,}")
            st.metric("Gross P&L", f"₹{gross_pnl:,.2f}")
            st.metric("Estimated net P&L", f"₹{net_pnl:,.2f}")

            if net_pnl > 0:
                st.success("Estimated profit")
            elif net_pnl < 0:
                st.error("Estimated loss")
            else:
                st.info("Estimated break-even")

            st.warning(
                "For option sellers, this calculator does not "
                "calculate margin, assignment, expiry payoff or "
                "maximum loss. Naked option selling can have "
                "very large or unlimited risk."
            )

# --------------------------------------------------
# 3. RISK MANAGEMENT
# --------------------------------------------------

with tab3:
    st.header("Risk Management")

    risk_percent = st.slider(
        "Maximum planned risk per trade (%)",
        min_value=0.25,
        max_value=3.0,
        value=1.0,
        step=0.25
    )

    risk_amount = capital * risk_percent / 100

    st.metric(
        "Maximum planned risk per trade",
        f"₹{risk_amount:,.2f}"
    )

    daily_percent = st.slider(
        "Maximum daily loss limit (%)",
        min_value=0.5,
        max_value=3.0,
        value=1.5,
        step=0.25
    )

    daily_limit = capital * daily_percent / 100

    st.metric(
        "Maximum planned daily loss",
        f"₹{daily_limit:,.2f}"
    )

    st.warning(
        "These are planning limits, not guaranteed stop-losses. "
        "Gaps, slippage and execution failures can cause larger losses."
    )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "MINOTRA OPTIONS PRO | Version 0.3 | "
    "Educational calculator - paper trading only"
)
