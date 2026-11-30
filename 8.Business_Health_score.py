
import streamlit as st
import pandas as pd

st.title("💎 Business Health Score")
st.caption("AI-powered business performance health assessment")

# ----------------------------------
# 1. Load Shared Financial Data
# ----------------------------------
records = st.session_state.get("financial_records", [])

if not records:
    st.warning("⚠️ No financial data available.")
    st.info("Please upload or add your financial data in the Financial Data page first.")
    st.stop()

df = pd.DataFrame(records)

if df.empty or "revenue" not in df.columns:
    st.error("Financial data is missing the Revenue column.")
    st.stop()

# ----------------------------------
# 2. Normalize Data
# ----------------------------------
df["revenue"] = pd.to_numeric(df["revenue"], errors="coerce")

if "total_expenses" in df.columns:
    df["total_expenses"] = pd.to_numeric(
        df["total_expenses"], errors="coerce"
    )
elif "cogs" in df.columns and "operating_expenses" in df.columns:
    df["cogs"] = pd.to_numeric(df["cogs"], errors="coerce")
    df["operating_expenses"] = pd.to_numeric(
        df["operating_expenses"], errors="coerce"
    )
    df["total_expenses"] = df["cogs"] + df["operating_expenses"]
else:
    st.error("Total Expenses data is missing.")
    st.stop()

df = df.dropna(subset=["revenue", "total_expenses"])

if df.empty:
    st.warning("No valid financial records found.")
    st.stop()

# ----------------------------------
# 3. Sort Records Chronologically
# ----------------------------------
if "year" in df.columns and "month" in df.columns:

    month_map = {
        "jan": 1, "january": 1,
        "feb": 2, "february": 2,
        "mar": 3, "march": 3,
        "apr": 4, "april": 4,
        "may": 5,
        "jun": 6, "june": 6,
        "jul": 7, "july": 7,
        "aug": 8, "august": 8,
        "sep": 9, "september": 9,
        "oct": 10, "october": 10,
        "nov": 11, "november": 11,
        "dec": 12, "december": 12
    }

    def convert_month(m):
        try:
            return int(m)
        except (ValueError, TypeError):
            return month_map.get(str(m).strip().lower(), 0)

    df["_month_num"] = df["month"].apply(convert_month)
    df["_year_num"] = pd.to_numeric(df["year"], errors="coerce")
    df = df.sort_values(["_year_num", "_month_num"])

elif "date" in df.columns:
    df["_date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.sort_values("_date")

elif "reporting_date" in df.columns:
    df["_date"] = pd.to_datetime(df["reporting_date"], errors="coerce")
    df = df.sort_values("_date")

# ----------------------------------
# 4. Aggregate Monthly Financials
# ----------------------------------
monthly = df.groupby(
    ["year", "month"], as_index=False
).agg({
    "revenue": "sum",
    "total_expenses": "sum"
}) if {"year", "month"}.issubset(df.columns) else df.copy()

if len(monthly) < 1:
    st.warning("Not enough financial records.")
    st.stop()

revenue = float(monthly.iloc[-1]["revenue"])
expenses = float(monthly.iloc[-1]["total_expenses"])
profit = revenue - expenses

# ----------------------------------
# 5. Calculate Metrics From Uploaded Data
# ----------------------------------
profit_margin = (
    (profit / revenue) * 100 if revenue > 0 else 0
)

if len(monthly) >= 2:
    previous_revenue = float(monthly.iloc[-2]["revenue"])

    growth = (
        ((revenue - previous_revenue) / previous_revenue) * 100
        if previous_revenue > 0 else 0
    )
else:
    previous_revenue = None
    growth = None

expense_ratio = (
    (expenses / revenue) * 100 if revenue > 0 else 100
)

# ----------------------------------
# 6. Score Helper
# ----------------------------------
def clamp(value, minimum=0, maximum=100):
    return max(minimum, min(maximum, value))

def get_status(score):
    if score >= 85:
        return "Excellent"
    elif score >= 70:
        return "Healthy"
    elif score >= 55:
        return "Needs Improvement"
    elif score >= 40:
        return "At Risk"
    else:
        return "Critical"

# ----------------------------------
# 7. Category Scores
# ----------------------------------

# Profitability score
profit_score = clamp((profit_margin / 25) * 100)

# Growth score (only if previous month exists)
growth_score = (
    clamp(((growth + 20) / 40) * 100)
    if growth is not None else None
)

# Cost efficiency score
cost_score = clamp(((100 - expense_ratio) / 50) * 100)

# ----------------------------------
# 8. Weighted Health Score
# ----------------------------------
# Score adjusts to available data.
# No fake liquidity/debt scores.

if growth_score is not None:
    health_score = (
        profit_score * 0.40
        + growth_score * 0.30
        + cost_score * 0.30
    )
else:
    health_score = (
        profit_score * 0.60
        + cost_score * 0.40
    )

health_score = round(health_score, 1)
status = get_status(health_score)

# ----------------------------------
# 9. Main Score
# ----------------------------------
st.divider()

col1, col2 = st.columns([1, 2])

with col1:
    st.metric(
        "Business Health Score",
        f"{health_score}/100",
        status
    )
    st.progress(int(health_score))

with col2:
    st.subheader(f"Business Status: {status}")

    if health_score >= 85:
        st.success("Your business is performing strongly.")
    elif health_score >= 70:
        st.info("Your business is healthy but has room to improve.")
    elif health_score >= 55:
        st.warning("Your business needs attention.")
    elif health_score >= 40:
        st.warning("Your business is at risk.")
    else:
        st.error("Your business is under significant pressure.")

# ----------------------------------
# 10. Financial KPIs
# ----------------------------------
st.divider()
st.subheader("Financial Overview")

col1, col2, col3, col4 = st.columns(4

)

col1.metric("Revenue", f"₹{revenue:,.0f}")
col2.metric("Total Expenses", f"₹{expenses:,.0f}")
col3.metric("Net Profit", f"₹{profit:,.0f}")
col4.metric("Profit Margin", f"{profit_margin:.1f}%")

if growth is not None:
    st.metric("Revenue Growth vs Previous Month", f"{growth:.1f}%")
else:
    st.info("Upload at least 2 months of data to calculate revenue growth.")

# ----------------------------------
# 11. Health Breakdown
# ----------------------------------
st.divider()
st.subheader("Health Breakdown")

scores = {
    "Profitability": profit_score,
    "Revenue Growth": growth_score,
    "Cost Efficiency": cost_score
}

weights = {
    "Profitability": "40%",
    "Revenue Growth": "30%",
    "Cost Efficiency": "30%"
}

for name, score in scores.items():

    if score is None:
        st.info(f"{name}: Insufficient data")
        continue

    c1, c2 = st.columns([3, 1])

    c1.write(f"**{name}** · Weight {weights[name]}")
    c2.write(f"{score:.1f}/100")

    st.progress(int(score))

# ----------------------------------
# 12. Business Insights
# ----------------------------------
st.divider()
st.subheader("Business Health Insights")

if profit_margin < 10:
    st.warning("Profit margin is low. Review pricing and operating expenses.")
elif profit_margin >= 20:
    st.success("Profitability is strong.")

if growth is not None:
    if growth < 0:
        st.error("Revenue is declining. Investigate sales performance.")
    elif growth > 10:
        st.success("Revenue growth is strong.")

if expense_ratio > 85:
    st.warning("Expenses consume a large share of revenue.")
elif expense_ratio < 60:
    st.success("Cost efficiency is good.")

if profit < 0:
    st.error("Your business is operating at a loss in the latest period.")

# ----------------------------------
# 13. Historical Data
# ----------------------------------
st.divider()
st.subheader("Uploaded Financial Records")

st.dataframe(
    monthly,
    use_container_width=True,
    hide_index=True
)

# ----------------------------------
# 14. Score Explanation
# ----------------------------------
with st.expander("How is this score calculated?"):

    st.write("""
    The Business Health Score uses your uploaded financial records.

    Profitability: 40%
    Revenue Growth: 30%
    Cost Efficiency: 30%

    If previous month data is unavailable,
    the score is calculated using only available metrics.

    Each category is scored between 0 and 100.

    The score is an analytical indicator and not a guarantee
    of future business performance.
    """)
