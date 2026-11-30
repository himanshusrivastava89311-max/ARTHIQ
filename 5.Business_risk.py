import numpy as np
import pandas as pd
import streamlit as st

st.markdown("---")
st.header("🛡️ AI Business Risk Monitor")
st.write("Identify possible sales, expense and profit risks before they become bigger problems.")
st.caption("Forecasts are estimates based on available data, not guaranteed predictions.")

business_stage = st.radio("Business stage", ["New Business", "Existing Business"],index=1, horizontal=True, key="risk_business_stage")

st.subheader("📊 Historical Data")
st.write("Upload monthly records, or use records already entered in your Business Advisor.")
uploaded_risk_file = st.file_uploader("Upload monthly history (CSV or Excel)", type=["csv", "xlsx"], key="risk_history_upload")

required_columns = ["month", "sales_units", "revenue", "cogs", "operating_expenses", "marketing_spend", "customers"]
numeric_columns = ["sales_units", "revenue", "cogs", "operating_expenses", "marketing_spend", "customers"]
df_risk = pd.DataFrame()

# Read uploaded file
if uploaded_risk_file is not None:
    try:
        if uploaded_risk_file.name.lower().endswith(".csv"):
            df_risk = pd.read_csv(uploaded_risk_file,sep=",",encoding="utf-8-sig")
        else:
            df_risk = pd.read_excel(uploaded_risk_file)
        df_risk.columns = df_risk.columns.astype(str).str.strip().str.lower().str.replace(" ", "_")
    except Exception as e:
        st.error(f"Could not read uploaded file: {e}")
else:
    existing_records = st.session_state.get("financial_records", [])
    if existing_records:
        df_risk = pd.DataFrame(existing_records)
        df_risk.columns = df_risk.columns.astype(str).str.strip().str.lower().str.replace(" ", "_")

# Add missing columns
for col in required_columns:
    if col not in df_risk.columns:
        df_risk[col] = pd.NaT if col == "month" else 0

# Convert numeric columns
for col in numeric_columns:
    df_risk[col] = pd.to_numeric(df_risk[col], errors="coerce")

# Clean data
df_risk = df_risk.dropna(subset=["revenue", "sales_units"])
df_risk = df_risk[(df_risk["revenue"] >= 0) & (df_risk["sales_units"] >= 0)].copy()

if not df_risk.empty:
    df_risk[numeric_columns] = df_risk[numeric_columns].fillna(0)
    df_risk["month"] = pd.to_datetime(df_risk["month"], errors="coerce")
    if df_risk["month"].notna().any():
        df_risk = df_risk.sort_values("month", na_position="last")
    st.success(f"Historical records loaded: {len(df_risk)}")
    st.dataframe(df_risk, use_container_width=True)
else:
    st.info("No usable historical records loaded.")

# Planning assumptions
st.subheader("🎯 Planning Assumptions")
st.caption("For a new business, enter expected monthly values. These are planning assumptions, not historical facts.")
c1, c2 = st.columns(2)

with c1:
    expected_units = st.number_input("Expected monthly units", min_value=0, value=100, step=10, key="risk_expected_units")
    expected_revenue = st.number_input("Expected monthly revenue (₹)", min_value=0.0, value=10000.0, step=1000.0, key="risk_expected_revenue")

with c2:
    expected_cogs = st.number_input("Expected monthly product cost (₹)", min_value=0.0, value=5000.0, step=500.0, key="risk_expected_cogs")
    expected_expenses = st.number_input("Other monthly expenses (₹)", min_value=0.0, value=2000.0, step=500.0, key="risk_expected_expenses")

run_risk_check = st.button("🔍 Analyze Business Risks", type="primary", key="run_business_risk_check")

if run_risk_check:
    risk_flags = []
    unit_change_pct = None
    revenue_change_pct = None
    profit_margin = None

    # Existing business historical analysis
    if business_stage == "Existing Business" and len(df_risk) >= 1:
        history = df_risk.copy()

        if history["month"].notna().any():
            history = history.dropna(subset=["month"])
            if not history.empty:
                history = history.groupby("month", as_index=False)[numeric_columns].sum().sort_values("month")

        history = history.tail(6)
        history=history.sort_values("month").reset_index(
            drop=True)
        
        st.write("DEBUG HISTORY:",history[["month","sales_units","revenue"]])

        if len(history) >= 1:
            units_history = history["sales_units"].tolist()
            revenue_history = history["revenue"].tolist()
            current_units = float(units_history[-1])
            current_revenue = float(revenue_history[-1])
            current_costs = float(history["cogs"].iloc[-1] + history["operating_expenses"].iloc[-1] + history["marketing_spend"].iloc[-1])
            current_profit = current_revenue - current_costs

            if len(history) >= 2:
                previous_units = float(units_history[-2])
                previous_revenue = float(revenue_history[-2])
                if previous_units != 0:
                    unit_change_pct = ((current_units - previous_units) / previous_units) * 100
                if previous_revenue != 0:
                    revenue_change_pct = ((current_revenue - previous_revenue) / previous_revenue) * 100

            if len(history) >= 3:
                x = np.arange(len(units_history))
                units_forecast = float(np.polyval(np.polyfit(x, units_history, 1), len(units_history)))
                revenue_forecast = float(np.polyval(np.polyfit(x, revenue_history, 1), len(revenue_history)))
                forecast_method = "Trend-based baseline; validate against future actual results."
            else:
                units_forecast = float(np.mean(units_history))
                revenue_forecast = float(np.mean(revenue_history))
                forecast_method = "Average-based estimate; limited history."

            units_forecast = max(0, units_forecast)
            revenue_forecast = max(0, revenue_forecast)
            confidence_note = "Compare forecasts with actual results every month."
        else:
            st.warning("Historical records could not be grouped. Using planning assumptions instead.")
            current_units = float(expected_units)
            current_revenue = float(expected_revenue)
            current_costs = float(expected_cogs + expected_expenses)
            current_profit = current_revenue - current_costs
            units_forecast = current_units
            revenue_forecast = current_revenue
            forecast_method = "Planning scenario only."
            confidence_note = "No usable monthly history."
    else:
        # New business or missing history
        current_units = float(expected_units)
        current_revenue = float(expected_revenue)
        current_costs = float(expected_cogs + expected_expenses)
        current_profit = current_revenue - current_costs
        units_forecast = current_units
        revenue_forecast = current_revenue
        forecast_method = "Planning scenario only; no historical trend is available."
        confidence_note = "No historical data: predictions cannot yet be validated."

    # Profit margin
    if current_revenue > 0:
        profit_margin = (current_profit / current_revenue) * 100

    # Risk detection
    if unit_change_pct is not None and unit_change_pct <= -10:
        risk_flags.append({
            "level": "High",
            "title": "Possible unit sales decline",
            "reason": f"Sales units changed by {unit_change_pct:.1f}%.",
            "actions": ["Review weekly orders and repeat customers.", "Check products with declining demand.", "Avoid increasing inventory without demand evidence."]
        })
    elif unit_change_pct is not None and unit_change_pct < 0:
        risk_flags.append({
            "level": "Medium",
            "title": "Units may decline",
            "reason": f"Sales units changed by {unit_change_pct:.1f}%.",
            "actions": ["Track weekly sales against the previous month.", "Ask customers why purchases may be slowing."]
        })

    if current_revenue > 0 and current_costs > current_revenue:
        risk_flags.append({
            "level": "High",
            "title": "Cost exceeds revenue",
            "reason": "Product and operating costs are greater than revenue.",
            "actions": ["Review supplier prices and operating expenses.", "Check product-level margins and selling prices.", "Prepare a short-term cash budget."]
        })
    elif profit_margin is not None and profit_margin < 10:
        risk_flags.append({
            "level": "Medium",
            "title": "Low estimated profit margin",
            "reason": f"Estimated profit margin is {profit_margin:.1f}%.",
            "actions": ["Identify products with weak margins.", "Negotiate supplier costs where possible.", "Review discounts and avoid unprofitable orders."]
        })

    if revenue_forecast <= 0:
        risk_flags.append({
            "level": "High",
            "title": "Revenue needs review",
            "reason": "The baseline estimates zero revenue.",
            "actions": ["Verify sales data and forecast assumptions.", "Check upcoming orders and customer demand."]
        })

    if not risk_flags:
        risk_flags.append({
            "level": "Monitor",
            "title": "No configured warning threshold triggered",
            "reason": "This does not mean the business has no risks.",
            "actions": ["Continue recording monthly sales and expenses.", "Review customer demand and cash availability regularly."]
        })

    # Dashboard output
    st.success("Business risk analysis completed!")
    st.markdown("---")
    st.subheader("📈 Next-Month Baseline Estimate")
    m1, m2, m3 = st.columns(3)

    m1.metric("Estimated Units", f"{units_forecast:,.0f}", delta=f"{unit_change_pct:.1f}%" if unit_change_pct is not None else None)
    m2.metric("Estimated Revenue", f"₹{revenue_forecast:,.0f}", delta=f"{revenue_change_pct:.1f}%" if revenue_change_pct is not None else None)
    m3.metric("Current Estimated Margin", f"{profit_margin:.1f}%" if profit_margin is not None else "Unavailable")

    st.caption(forecast_method)
    st.info(confidence_note)
    st.subheader("🚨 Risk Alerts & Action Plan")
    # AI Recommended Actions
    st.subheader("🤖 AI Recommended Actions")

    if current_profit < 0:
        st.error("AI Recommendation: Business is running at a loss.")
        st.write("1. Reduce unnecessary operating expenses.")
        st.write("2. Review product selling prices.")
        st.write("3. Negotiate lower supplier costs.")
        st.write("4. Focus on profitable products.")
    elif profit_margin is not None and profit_margin < 10:
        st.warning("AI Recommendation: Profit margin is low.")
        st.write("1. Improve product margins.")
        st.write("2. Reduce unnecessary expenses.")
        st.write("3. Increase sales of high-margin products.")
    elif unit_change_pct is not None and unit_change_pct < 0:
        st.warning("AI Recommendation: Sales are declining.")
        st.write("1. Contact existing customers.")
        st.write("2. Improve marketing campaigns.")
        st.write("3. Identify declining products.")
    else:
        st.success("AI Recommendation: Business performance looks stable.")
        st.write("1. Continue monitoring monthly revenue.")
        st.write("2. Maintain customer relationships.")
        st.write("3. Track expenses and profit margins.")

    for risk in risk_flags:
        if risk["level"] == "High":
            st.error(f"🔴 {risk['level']} Risk: {risk['title']}")
        elif risk["level"] == "Medium":
            st.warning(f"🟠 {risk['level']} Risk: {risk['title']}")
        else:
            st.info(f"🔵 {risk['level']}: {risk['title']}")

        st.write(risk["reason"])
        st.write("Recommended Actions:")
        for action in risk["actions"]:
            st.markdown(f"- {action}")

    with st.expander("View calculation details"):
        st.write("Current Revenue:", current_revenue)
        st.write("Current Costs:", current_costs)
        st.write("Current Profit:", current_profit)
        st.write("Unit Change %:", unit_change_pct)
        st.write("Revenue Change %:", revenue_change_pct)
        st.write("History Rows:", len(df_risk))
        st.write("History Columns:", df_risk.columns.tolist())