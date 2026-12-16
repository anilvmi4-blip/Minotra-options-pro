



# ==========================================
# 4. ARBITRAGE OPPORTUNITY RANKING
# ==========================================

st.divider()
st.header("4. Arbitrage Opportunity Ranking")

st.info(
    "Manual-input comparison only. No live NSE or Zerodha data is connected."
)

opportunities = []

for i in range(1, 6):
    with st.expander(f"Opportunity {i}", expanded=(i == 1)):
        name = st.text_input(
            "Stock / Index name",
            value="",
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

            days = st.number_input(
                "Expected holding days",
                min_value=1,
                value=7,
                key=f"rank_days_{i}"
            )

        if name.strip() and deployed > 0:
            net = gross - costs
            roi = (net / deployed) * 100
            annualised = roi * 365 / days

            opportunities.append({
                "Opportunity": name,
                "Net Profit (₹)": round(net, 2),
                "Capital (₹)": round(deployed, 2),
                "Return (%)": round(roi, 3),
                "Days": days,
                "Annualised (%)": round(annualised, 2)
            })

if opportunities:
    ranked = sorted(
        opportunities,
        key=lambda x: x["Return (%)"],
        reverse=True
    )

    st.subheader("Ranked Opportunities")
    st.dataframe(ranked, use_container_width=True)

    best = ranked[0]

    st.success(
        f"Highest estimated return: {best['Opportunity']} "
        f"({best['Return (%)']}%)"
    )

    st.warning(
        "Ranking is based on your inputs, not verified market prices. "
        "Check execution costs, margin, liquidity and settlement risk."
    )
else:
    st.write("Enter at least one opportunity to see the ranking.")
