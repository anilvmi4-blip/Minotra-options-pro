




import streamlit as st
import pandas as pd
from kiteconnect import KiteConnect
from streamlit_autorefresh import st_autorefresh

# ==========================================
# MINOTRA OPTIONS PRO - VERSION 0.4
# ==========================================

st.set_page_config(
    page_title="MINOTRA OPTIONS PRO",
    page_icon="📈",
    layout="wide"
)
# ===== ZERODHA KITE CONNECT LOGIN =====

st.subheader("Zerodha Connection")

if "kite_access_token" not in st.session_state:
    st.session_state.kite_access_token = None

try:
    api_key = st.secrets["KITE_API_KEY"]
    api_secret = st.secrets["KITE_API_SECRET"]

    kite = KiteConnect(api_key=api_key)
        

    if st.session_state.kite_access_token:
        kite.set_access_token(
            st.session_state.kite_access_token
        )

    st.markdown(
        f"[Login securely to Zerodha]({kite.login_url()})"
    )

    request_token = st.query_params.get("request_token", "")

    if request_token:
        st.success("Zerodha authorisation received!")
    else:
        st.info("Please log in to Zerodha first.")

    if st.button("Connect and Verify Zerodha"):
        if request_token.strip():
            try:
                data = kite.generate_session(
                    request_token.strip(),
                    api_secret=api_secret
                )

                st.session_state.kite_access_token = data["access_token"]

                kite.set_access_token(
                    st.session_state.kite_access_token
                )

                profile = kite.profile()

                st.success("Zerodha connection successful!")
                st.write("Account:", profile.get("user_name"))

            except Exception as e:
                st.error(f"Login failed: {e}")
        else:
            st.warning("Please enter your request token.")

except Exception:
    st.error("Please check your Streamlit API credentials.")

if st.session_state.kite_access_token:
    st.success("Zerodha session is active.")

# ===== END ZERODHA LOGIN =====
# ===== LIVE MARKET DATA TEST =====
if st.session_state.kite_access_token:
    st.subheader("Live Market Prices")

    if st.button("Fetch NIFTY and BANK NIFTY Prices"):
        try:
            prices = kite.ltp([
                "NSE:NIFTY 50",
                "NSE:NIFTY BANK"
            ])

            for symbol, data in prices.items():
                st.metric(
                    label=symbol,
                    value=f"₹{data['last_price']:,.2f}"
                )

        except Exception as e:
            st.error(f"Market data error: {e}")

# ===== ATM FOCUSED LIVE OPTIONS SCANNER =====

if st.session_state.kite_access_token:
    st.subheader("ATM Focused Options Scanner")

    underlying = st.selectbox(
        "Select Index",
        ["NIFTY", "BANKNIFTY"],
        key="atm_index"
    )

    if "option_contracts" not in st.session_state:
        st.session_state.option_contracts = []

    if "option_oi_snapshot" not in st.session_state:
        st.session_state.option_oi_snapshot = {}
    if "option_price_snapshot" not in st.session_state:
         st.session_state.option_price_snapshot = {}
    if st.button("Load Options Contracts"):
        try:
            instruments = kite.instruments("NFO")

            contracts = [
                item for item in instruments
                if item["name"] == underlying
                and item["segment"] == "NFO-OPT"
                and item["instrument_type"] in ["CE", "PE"]
            ]

            st.session_state.option_contracts = contracts
            st.success(f"Loaded {len(contracts)} contracts.")

        except Exception as e:
            st.error(f"Contract loading error: {e}")

    contracts = st.session_state.option_contracts

    if contracts:
        expiry_dates = sorted(
            set(str(x["expiry"]) for x in contracts)
        )

        selected_expiry = st.selectbox(
            "Select Expiry",
            expiry_dates,
            key="atm_expiry"
        )

        expiry_contracts = [
            x for x in contracts
            if str(x["expiry"]) == selected_expiry
        ]

        index_symbol = (
            "NSE:NIFTY 50"
            if underlying == "NIFTY"
            else "NSE:NIFTY BANK"
        )

        
        if st.button("Fetch ATM Option Chain"):
            try:
                spot_data = kite.ltp([index_symbol])
                spot = spot_data[index_symbol]["last_price"]

                strikes = sorted(set(
                    float(x["strike"])
                    for x in expiry_contracts
                ))

                if not strikes:
                    st.warning("No option strikes found for this expiry.")
                else:
                    atm_strike = min(
                        strikes,
                        key=lambda x: abs(x - spot)
                    )

                    atm_position = strikes.index(atm_strike)

                    selected_strikes = strikes[
                        max(0, atm_position - 5):
                        atm_position + 6
                    ]

                    st.metric("Index Spot Price", f"₹{spot:,.2f}")
                    st.metric("ATM Strike", f"{atm_strike:,.0f}")

                    selected_contracts = [
                        x for x in expiry_contracts
                        if float(x["strike"]) in selected_strikes
                    ]

                    symbols = [
                        "NFO:" + x["tradingsymbol"]
                        for x in selected_contracts
                    ]

                    quotes = {}

                    for start in range(0, len(symbols), 200):
                        batch = symbols[start:start + 200]
                        quotes.update(kite.quote(batch))

                    rows = []
                    current_oi = {}
                    current_prices = {}
                    call_oi = 0
                    put_oi = 0

                    for item in selected_contracts:
                        symbol = "NFO:" + item["tradingsymbol"]
                        quote = quotes.get(symbol, {})

                        if not quote:
                            continue

                        oi = quote.get("oi", 0)
                        ltp = quote.get("last_price", 0)
                        volume = quote.get("volume", 0)

                        if item["instrument_type"] == "CE":
                            call_oi += oi
                        else:
                            put_oi += oi

                        previous_oi = (
                            st.session_state.option_oi_snapshot.get(symbol)
                        )

                        previous_ltp = (
                            st.session_state.option_price_snapshot.get(symbol)
                        )

                        oi_change = (
                            oi - previous_oi
                            if previous_oi is not None else None
                        )

                        ltp_change = (
                            ltp - previous_ltp
                            if previous_ltp is not None else None
                        )

                        ltp_change_pct = (
                            (ltp_change / previous_ltp) * 100
                            if previous_ltp is not None and previous_ltp > 0
                            else None
                        )

                        if oi_change is None or ltp_change is None:
                            oi_signal = "BASELINE"
                        elif oi_change > 0 and ltp_change > 0:
                            oi_signal = "LONG BUILDUP"
                        elif oi_change > 0 and ltp_change < 0:
                            oi_signal = "SHORT BUILDUP"
                        elif oi_change < 0 and ltp_change > 0:
                            oi_signal = "SHORT COVERING"
                        elif oi_change < 0 and ltp_change < 0:
                            oi_signal = "LONG UNWINDING"
                        else:
                            oi_signal = "NEUTRAL"

                        current_oi[symbol] = oi
                        current_prices[symbol] = ltp

                        depth = quote.get("depth", {})
                        buy = depth.get("buy", [])
                        sell = depth.get("sell", [])

                        bid = buy[0].get("price", 0) if buy else 0
                        ask = sell[0].get("price", 0) if sell else 0

                        bid_qty = buy[0].get("quantity", 0) if buy else 0
                        ask_qty = sell[0].get("quantity", 0) if sell else 0

                        spread = (
                            ask - bid
                            if bid > 0 and ask > 0 else None
                        )

                        spread_pct = (
                            (spread / ((ask + bid) / 2)) * 100
                            if spread is not None and (ask + bid) > 0
                            else None
                        )

                        quote_status = (
                            "OK"
                            if bid > 0 and ask > 0 and ask >= bid
                            else "CHECK"
                        )

                        rows.append({
                            "Strike": item["strike"],
                            "Type": item["instrument_type"],
                            "Symbol": item["tradingsymbol"],
                            "LTP": ltp,
                            "LTP Change": ltp_change,
                            "LTP Change %": ltp_change_pct,
                            "Bid": bid,
                            "Ask": ask,
                            "Bid Qty": bid_qty,
                            "Ask Qty": ask_qty,
                            "Spread": spread,
                            "Spread %": spread_pct,
                            "Quote Status": quote_status,
                            "Volume": volume,
                            "OI": oi,
                            "Change in OI": oi_change,
                            "OI Signal": oi_signal
                        })

                    st.session_state.option_oi_snapshot.update(current_oi)
                    st.session_state.option_price_snapshot.update(current_prices)

                    if rows:
                        df = pd.DataFrame(rows)

                        df = df.sort_values(
                            ["Strike", "Type"]
                        ).reset_index(drop=True)

                        st.session_state["live_option_chain"] = df.copy()

                        st.subheader("11 Strike ATM Option Chain")
                        st.dataframe(
                            df,
                            use_container_width=True
                        )

                        pcr = (
                            put_oi / call_oi
                            if call_oi > 0 else None
                        )

                        if pcr is not None:
                            st.metric(
                                "PCR (Selected Strikes)",
                                f"{pcr:.2f}"
                            )
                        else:
                            st.warning("PCR unavailable: call OI is zero.")

                        st.success(
                            f"Live quotes received for {len(rows)} contracts."
                        )

                        st.caption(
                            "OI change is measured against the previous "
                            "successful fetch in this app session. "
                            "The first fetch establishes the baseline."
                        )

                    else:
                        st.warning("No live option quotes were returned.")

            except Exception as e:
                st.error(f"Option chain error: {e}")


                    
    else:
        st.info("Tap Load Options Contracts first.")

capital = st.number_input(
    "Available trading capital (₹)",
    min_value=10000.0,
    value=500000.0,
    step=10000.0
)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Cash-Futures Arbitrage",
    "Options P&L",
    "Risk Management",
    "Opportunity Ranking",
    "Stock Options Scanner"
])
# ==========================================
# 1. CASH-FUTURES ARBITRAGE
# ==========================================

with tab1:

    st.header("Cash-Futures Arbitrage")

    market = st.selectbox(
        "Market",
        ["Stock Futures", "NIFTY Basket", "BANK NIFTY Basket"]
    )

    col1, col2 = st.columns(2)

    with col1:
        spot = st.number_input(
            "Cash / basket buy value per unit (₹)",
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

    with col2:
        funding_rate = st.number_input(
            "Annual funding rate (%)",
            min_value=0.0,
            value=8.0
        )

        margin_percent = st.number_input(
            "Estimated futures margin required (%)",
            min_value=0.0,
            max_value=100.0,
            value=20.0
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

    if st.button("Calculate Arbitrage", key="arb_calc"):

        if spot <= 0 or future <= 0:
            st.error("Enter valid cash and futures prices.")

        else:
            cash_value = spot * quantity
            futures_value = future * quantity

            gross = (future - spot) * quantity

            funding = (
                cash_value * funding_rate / 100 * days / 365
            )

            net = gross - funding - charges + dividend

            futures_margin = (
                futures_value * margin_percent / 100
            )

            total_capital = cash_value + futures_margin

            st.subheader("Arbitrage Results")

            c1, c2 = st.columns(2)

            with c1:
                st.metric("Gross spread", f"₹{gross:,.2f}")
                st.metric("Funding cost", f"₹{funding:,.2f}")
                st.metric("Estimated net profit", f"₹{net:,.2f}")

            with c2:
                st.metric(
                    "Estimated futures margin",
                    f"₹{futures_margin:,.2f}"
                )

                st.metric(
                    "Total estimated capital required",
                    f"₹{total_capital:,.2f}"
                )

            if total_capital > 0:
                roi = net / total_capital * 100
                annualised = roi * 365 / days

                st.metric(
                    "Return on total capital",
                    f"{roi:.3f}%"
                )

                st.metric(
                    "Indicative simple annualised return",
                    f"{annualised:.2f}%"
                )

            if total_capital > capital:
                st.error(
                    "Required capital exceeds your available capital. "
                    "Do not treat this trade as feasible."
                )

            elif net > 0:
                st.success(
                    "Positive estimated return. Verify prices, "
                    "charges, margin and execution risks."
                )

            else:
                st.error("Estimated net return is not positive.")

            if market == "Stock Futures":
                st.warning(
                    "Stock futures may involve physical settlement "
                    "at expiry. Check delivery obligations and "
                    "broker margin requirements."
                )

            else:
                st.info(
                    "Index basket results are estimates. Include "
                    "basket tracking, rebalancing and execution costs."
                )

            st.caption(
                "The margin percentage is your estimate, not a "
                "live Zerodha margin quote."
            )

# ==========================================
# 2. OPTIONS P&L CALCULATOR
# ==========================================

with tab2:

    st.header("Options P&L Calculator")

    option_type = st.selectbox(
        "Option position",
        ["Buy CE", "Buy PE", "Sell CE", "Sell PE"]
    )

    col1, col2 = st.columns(2)

    with col1:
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

    with col2:
        lot_size = st.number_input(
            "Quantity per lot",
            min_value=1,
            value=65
        )

        option_charges = st.number_input(
            "Estimated total charges (₹)",
            min_value=0.0,
            value=100.0
        )

    if st.button("Calculate Options P&L", key="options_calc"):

        total_quantity = lots * lot_size

        if option_type.startswith("Buy"):
            gross_pnl = (
                exit_price - entry
            ) * total_quantity

        else:
            gross_pnl = (
                entry - exit_price
            ) * total_quantity

        net_pnl = gross_pnl - option_charges

        st.subheader("Options Results")

        c1, c2 = st.columns(2)

        with c1:
            st.metric("Gross P&L", f"₹{gross_pnl:,.2f}")

        with c2:
            st.metric("Estimated net P&L", f"₹{net_pnl:,.2f}")

        if net_pnl > 0:
            st.success("Estimated profit")
        else:
            st.error("Estimated loss")

        st.info(
            f"Total quantity: {total_quantity}. "
            "This calculator does not model Greeks, "
            "volatility changes or margin."
        )

# ==========================================
# 3. RISK MANAGEMENT
# ==========================================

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

# ==========================================
# 4. ARBITRAGE OPPORTUNITY RANKING
# ==========================================

with tab4:

    st.header("Arbitrage Opportunity Ranking")

    st.info(
        "Enter up to five opportunities manually. "
        "The software ranks them using estimated return on capital."
    )

    opportunities = []

    for i in range(1, 6):

        with st.expander(
            f"Opportunity {i}",
            expanded=(i == 1)
        ):

            name = st.text_input(
                "Stock / Index name",
                key=f"rank_name_{i}"
            )

            col1, col2 = st.columns(2)

            with col1:
                gross = st.number_input(
                    "Expected gross profit (₹)",
                    min_value=0.0,
                    value=0.0,
                    key=f"rank_gross_{i}"
                )

                costs = st.number_input(
                    "Total charges and funding (₹)",
                    min_value=0.0,
                    value=0.0,
                    key=f"rank_costs_{i}"
                )

            with col2:
                deployed = st.number_input(
                    "Total capital deployed (₹)",
                    min_value=0.0,
                    value=0.0,
                    key=f"rank_capital_{i}"
                )

                holding_days = st.number_input(
                    "Expected holding days",
                    min_value=1,
                    value=7,
                    key=f"rank_days_{i}"
                )

            if name.strip() and deployed > 0:

                net = gross - costs

                roi = net / deployed * 100

                annualised = roi * 365 / holding_days

                opportunities.append({
                    "Opportunity": name,
                    "Net Profit (₹)": round(net, 2),
                    "Capital (₹)": round(deployed, 2),
                    "Return (%)": round(roi, 3),
                    "Holding Days": holding_days,
                    "Annualised (%)": round(annualised, 2)
                })

    if opportunities:

        ranked = sorted(
            opportunities,
            key=lambda x: x["Return (%)"],
            reverse=True
        )

        st.subheader("Ranked Opportunities")

        st.dataframe(
            ranked,
            use_container_width=True
        )

        best = ranked[0]

        st.success(
            f"Highest estimated return: "
            f"{best['Opportunity']} "
            f"({best['Return (%)']}%)"
        )

        st.warning(
            "The ranking is based entirely on manual inputs. "
            "A high estimated return does not mean a safe or "
            "guaranteed opportunity."
        )

    else:

        st.write(
            "Enter an opportunity name and deployed capital "
            "to see the ranking."
        )

# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "MINOTRA OPTIONS PRO | Version 0.4 | "
    "Educational calculator - paper trading only"
)

# ==================================================
# MINOTRA OPTIONS PRO V0.5 - SIGNAL DASHBOARD
# ==================================================

st.divider()
st.header("MINOTRA OPTIONS PRO V0.5 - Signal Dashboard")

if "live_option_chain" in st.session_state:
    signal_df = st.session_state["live_option_chain"].copy()

    required = {"Type", "Symbol", "OI", "Change in OI", "LTP Change"}
    if required.issubset(signal_df.columns):

        signal_df["Change in OI"] = pd.to_numeric(
            signal_df["Change in OI"], errors="coerce"
        )
        signal_df["LTP Change"] = pd.to_numeric(
            signal_df["LTP Change"], errors="coerce"
        )

        valid = signal_df.dropna(
            subset=["Change in OI", "LTP Change"]
        ).copy()

        if not valid.empty:
            valid["Signal"] = "NEUTRAL"

            valid.loc[
                (valid["Change in OI"] > 0) &
                (valid["LTP Change"] > 0),
                "Signal"
            ] = "LONG BUILDUP"

            valid.loc[
                (valid["Change in OI"] > 0) &
                (valid["LTP Change"] < 0),
                "Signal"
            ] = "SHORT BUILDUP"

            valid.loc[
                (valid["Change in OI"] < 0) &
                (valid["LTP Change"] > 0),
                "Signal"
            ] = "SHORT COVERING"

            valid.loc[
                (valid["Change in OI"] < 0) &
                (valid["LTP Change"] < 0),
                "Signal"
            ] = "LONG UNWINDING"

            st.subheader("Market Activity Summary")

            col1, col2, col3 = st.columns(3)

            bullish = int(
                valid["Signal"].isin(
                    ["LONG BUILDUP", "SHORT COVERING"]
                ).sum()
            )

            bearish = int(
                valid["Signal"].isin(
                    ["SHORT BUILDUP", "LONG UNWINDING"]
                ).sum()
            )

            col1.metric("Bullish activity", bullish)
            col2.metric("Bearish activity", bearish)
            col3.metric("Contracts analysed", len(valid))

            if bullish > bearish:
                st.success("More bullish activity in the selected contracts.")
            elif bearish > bullish:
                st.warning("More bearish activity in the selected contracts.")
            else:
                st.info("Mixed or balanced market activity.")

            st.subheader("Call Options (CE)")
            ce = valid[valid["Type"] == "CE"].copy()

            if not ce.empty:
                st.dataframe(
                    ce.sort_values(
                        "Change in OI",
                        ascending=False
                    ),
                    use_container_width=True
                )

            st.subheader("Put Options (PE)")
            pe = valid[valid["Type"] == "PE"].copy()

            if not pe.empty:
                st.dataframe(
                    pe.sort_values(
                        "Change in OI",
                        ascending=False
                    ),
                    use_container_width=True
                )

            st.subheader("Top 5 Contracts by OI Increase")
            top = valid.nlargest(5, "Change in OI")

            st.dataframe(
                top[
                    ["Symbol", "Type", "LTP", "Change in OI",
                     "LTP Change", "Signal"]
                ],
                use_container_width=True
            )

            st.caption(
                "Signals are based on two successful snapshots. "
                "They are preliminary indicators, not trading advice."
            )

        else:
            st.info(
                "Fetch the option chain at least twice to calculate "
                "price and OI changes."
            )

    else:
        st.warning(
            "The saved option-chain data does not contain all "
            "required signal columns."
        )

else:
    st.info("Fetch the ATM option chain first.")

# ==========================================
# MINOTRA OPTIONS PRO V0.6
# ADVANCED OPTIONS SIGNAL DASHBOARD
# ==========================================

st.divider()
st.header("MINOTRA OPTIONS PRO V0.6 - Advanced Signals")

if "live_option_chain" in st.session_state:
    signal_data = st.session_state["live_option_chain"].copy()

    required_columns = [
        "Symbol", "Type", "LTP", "Change in OI",
        "LTP Change", "Volume", "OI Signal",
        "Spread %"
    ]

    if all(col in signal_data.columns for col in required_columns):

        signal_data["Liquidity"] = (
            signal_data["Volume"].fillna(0)
        )

        signal_data["Spread %"] = pd.to_numeric(
            signal_data["Spread %"], errors="coerce"
        )
        signal_data["Change in OI"] = pd.to_numeric(
    signal_data["Change in OI"], errors="coerce"
).fillna(0)

        signal_data["LTP Change"] = pd.to_numeric(
        signal_data["LTP Change"], errors="coerce"
).fillna(0)
        signal_data["Signal Strength"] = (
         signal_data["Change in OI"].abs()
        * signal_data["LTP Change"].abs()
        )

        signal_data["Risk"] = signal_data["Spread %"].apply(
            lambda x: "HIGH" if pd.isna(x) or x > 1
            else "MODERATE" if x > 0.5
            else "LOW"
        )

        ce_data = signal_data[signal_data["Type"] == "CE"].copy()
        pe_data = signal_data[signal_data["Type"] == "PE"].copy()

        st.subheader("CALL OPTIONS (CE)")
        st.write("Call contracts analysed:", len(ce_data))

        if not ce_data.empty:
            ce_ranked = ce_data.sort_values(
                "Signal Strength", ascending=False
            ).head(5)

            st.dataframe(
                ce_ranked[
                    ["Symbol", "LTP", "LTP Change",
                     "Change in OI", "OI Signal", "Risk"]
                ],
                use_container_width=True
            )
        else:
            st.info("No Call contracts available.")

        st.divider()

        st.subheader("PUT OPTIONS (PE)")
        st.write("Put contracts analysed:", len(pe_data))

        if not pe_data.empty:
            pe_ranked = pe_data.sort_values(
                "Signal Strength", ascending=False
            ).head(5)

            st.dataframe(
                pe_ranked[
                    ["Symbol", "LTP", "LTP Change",
                     "Change in OI", "OI Signal", "Risk"]
                ],
                use_container_width=True
            )
        else:
            st.info("No Put contracts available.")

        st.warning(
            "Signals are preliminary indicators based on "
            "two snapshots. They are not guaranteed predictions "
            "or trading recommendations. Paper trading only."
        )

    else:
        st.info("Required option-chain columns are missing.")

else:
    st.info("Fetch the ATM option chain first.")
    # =====================================
# STOCK AND INDEX OPTIONS SCANNER
# =====================================


with tab5:
    st.header("MINOTRA OPTIONS PRO V0.8 - Live Options Scanner")

    if not st.session_state.get("kite_access_token"):
        st.warning("Connect to Zerodha first.")
    else:
        if "stock_option_contracts" not in st.session_state:
            st.session_state.stock_option_contracts = []

        if "stock_option_snapshots" not in st.session_state:
            st.session_state.stock_option_snapshots = {}

        if "stock_option_results" not in st.session_state:
            st.session_state.stock_option_results = None

        st.write(
            "Select an NSE F&O stock or index, expiry and fetch "
            "its live option-chain quotes."
        )

        if st.button("Load / Refresh Stock & Index Contracts"):
            try:
                instruments = kite.instruments("NFO")

                contracts = [
                    x for x in instruments
                    if x.get("segment") == "NFO-OPT"
                    and x.get("instrument_type") in ["CE", "PE"]
                ]

                st.session_state.stock_option_contracts = contracts
                st.success(
                    f"Loaded {len(contracts)} option contracts."
                )

            except Exception as e:
                st.error(f"Contract loading failed: {e}")

        contracts = st.session_state.stock_option_contracts

        if contracts:
            names = sorted(set(
                x["name"] for x in contracts if x.get("name")
            ))

            selected_name = st.selectbox(
                "Select Index or Stock",
                names,
                key="v08_selected_name"
            )

            selected_contracts = [
                x for x in contracts
                if x.get("name") == selected_name
            ]

            expiries = sorted(set(
                x["expiry"] for x in selected_contracts
                if x.get("expiry") is not None
            ))

            if expiries:
                expiry = st.selectbox(
                    "Select Expiry",
                    expiries,
                    format_func=lambda x: x.strftime("%d-%b-%Y")
                    if hasattr(x, "strftime") else str(x),
                    key="v08_selected_expiry"
                )

                chain = [
                    x for x in selected_contracts
                    if x.get("expiry") == expiry
                ]

                st.write("Contracts in selected expiry:", len(chain))

                auto_refresh = st.checkbox(
                    "Auto-refresh option chain every 30 seconds",
                    key="v08_auto_refresh"
                )

                if auto_refresh:
                    st_autorefresh(
                        interval=30000,
                        key="v08_option_chain_refresh"
                    )

                if st.button("Fetch Live Option Chain", type="primary") or auto_refresh:
                    try:
                        symbols = [
                            "NFO:" + x["tradingsymbol"]
                            for x in chain
                        ]

                        quote_data = {}

                        for start in range(0, len(symbols), 200):
                            batch = symbols[start:start + 200]
                            quote_data.update(kite.quote(batch))

                        missing_quotes = [
                            s for s in symbols
                            if s not in quote_data
                        ]

                        if missing_quotes:
                            st.warning(
                                f"{len(missing_quotes)} quotes unavailable."
                            )

                        if not any(s in quote_data for s in symbols):
                            st.error("No option quotes received.")
                            st.stop()

                        fetch_time = pd.Timestamp.now(
                            tz="Asia/Kolkata"
                        ).strftime("%d-%m-%Y %I:%M:%S %p")

                        st.caption(
                            f"Last successful fetch: {fetch_time} IST"
                        )

                        rows = []

                        for contract in chain:
                            key = "NFO:" + contract["tradingsymbol"]
                            q = quote_data.get(key)

                            if q is None:
                                continue

                            bid = (
                                (q.get("depth") or {}).get("buy")
                                or [{}]
                            )[0].get("price")

                            ask = (
                                (q.get("depth") or {}).get("sell")
                                or [{}]
                            )[0].get("price")

                            prev_close = (
                                q.get("ohlc") or {}
                            ).get("close")

                            ltp = q.get("last_price", 0)

                            price_change = (
                                ltp - prev_close
                                if prev_close is not None
                                else None
                            )

                            change_pct = (
                                (ltp - prev_close) / prev_close * 100
                                if prev_close
                                else None
                            )

                            spread = (
                                ask - bid
                                if ask is not None
                                and bid is not None
                                else None
                            )

                            rows.append({
                                "Symbol": contract["tradingsymbol"],
                                "Strike": float(contract["strike"]),
                                "Type": contract["instrument_type"],
                                "LTP": ltp,
                                "Previous Close": prev_close,
                                "Price Change": price_change,
                                "Change %": change_pct,
                                "Bid": bid,
                                "Ask": ask,
                                "Spread": spread,
                                "Volume": q.get("volume", 0),
                                "OI": q.get("oi", 0),
                                "Expiry": str(expiry)
                            })
                        df = pd.DataFrame(rows)

                        snapshot_key = (
                            selected_name + "_" + str(expiry)
                        )

                        previous = st.session_state.stock_option_snapshots.get(
                            snapshot_key
                        )

                        if previous is not None:
                            df = df.merge(
                                previous[
                                    ["Symbol", "OI", "LTP"]
                                ].rename(columns={
                                    "OI": "Previous OI",
                                    "LTP": "Previous LTP"
                                }),
                                on="Symbol",
                                how="left"
                            )

                            df["Change in OI"] = (
                                df["OI"] - df["Previous OI"]
                            ).fillna(0)

                            df["LTP Change"] = (
                                df["LTP"] - df["Previous LTP"]
                            ).fillna(0)

                        else:
                            df["Change in OI"] = 0
                            df["LTP Change"] = 0

                        st.session_state.stock_option_snapshots[
                            snapshot_key
                        ] = df[["Symbol", "OI", "LTP"]].copy()

                        st.session_state.stock_option_results = df

                        st.success(
                            f"Fetched {len(df)} option contracts."
                        )

                        if previous is None:
                            st.info(
                                "First snapshot saved. Fetch again later "
                                "to calculate OI and price changes."
                            )

                    except Exception as e:
                        st.error(f"Live option-chain fetch failed: {e}")

                result = st.session_state.stock_option_results

                if result is not None:
                    st.subheader("Live Option Chain")

                    ce = result[result["Type"] == "CE"].copy()
                    pe = result[result["Type"] == "PE"].copy()

                    st.subheader("CALL OPTIONS (CE)")
                    st.dataframe(
                        ce.sort_values("Strike"),
                        use_container_width=True
                    )

                    st.subheader("PUT OPTIONS (PE)")
                    st.dataframe(
                        pe.sort_values("Strike"),
                        use_container_width=True
                    )

                    st.subheader("Market Activity Summary")

                    bullish = len(result[
                        (result["Change in OI"] > 0)
                        & (result["LTP Change"] > 0)
                    ])

                    bearish = len(result[
                        (result["Change in OI"] > 0)
                        & (result["LTP Change"] < 0)
                    ])

                    c1, c2, c3 = st.columns(3)
                    c1.metric("Positive OI + Price", bullish)
                    c2.metric("Positive OI + Falling Price", bearish)
                    c3.metric("Contracts analysed", len(result))

                    st.caption(
                        "These are preliminary price/OI combinations, "
                        "not guaranteed trading signals."
                    )

                    st.warning(
                        "Paper trading only. OI changes are measured "
                        "between your two snapshots, not exchange-provided "
                        "intraday OI changes."
                    )

            else:
                st.warning("No expiry dates found for this selection.")

        else:
            st.info(
                "Tap Load / Refresh Stock & Index Contracts first."
            )
