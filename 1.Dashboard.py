import streamlit as st
import pandas as pd
import plotly.express as px
from intergity.py

st.title("AI Business Growth Advisor")
st.subheader("Revenue Growth Dashboard")

# Upload financial data
uploaded_file = st.file_uploader(
    "Upload Financial Data",
    type=["csv", "xlsx"]
)

if uploaded_file is not None:

    # Read uploaded file
    if uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    # Normalize column names
    df.columns = df.columns.str.strip().str.lower()

    # Find revenue column
    revenue_col = None

    for col in ["revenue", "total revenue", "total_revenue"]:
        if col in df.columns:
            revenue_col = col
            break

    # Find month column
    month_col = None

    for col in ["month", "date", "period"]:
        if col in df.columns:
            month_col = col
            break

    if revenue_col and month_col:

        df["Revenue"] = pd.to_numeric(
            df[revenue_col], errors="coerce"
        )

        df = df.dropna(subset=["Revenue"])

        # Convert month to date if possible
        df["Month"] = pd.to_datetime(
            df[month_col], errors="coerce"
        )

        df = df.dropna(subset=["Month"])

        # Sort months
        df = df.sort_values("Month")

        # Calculate growth
        df["Growth"] = df["Revenue"].pct_change() * 100

        # Latest revenue
        latest_revenue = df["Revenue"].iloc[-1]

        # Latest growth
        latest_growth = df["Growth"].iloc[-1]

        # Dashboard metrics
        col1, col2 = st.columns(2)

        col1.metric(
            "Latest Revenue",
            f"₹{latest_revenue:,.0f}"
        )

        col2.metric(
            "Revenue Growth",
            f"{latest_growth:.2f}%"
            if pd.notna(latest_growth) else "N/A"
        )

        # Revenue chart
        st.subheader("Monthly Revenue Trend")

        fig = px.line(
            df,
            x="Month",
            y="Revenue",
            markers=True,
            title="Revenue Growth Chart"
        )

        fig.update_layout(
            xaxis_title="Month",
            yaxis_title="Revenue (₹)",
            hovermode="x unified"
        )

        st.plotly_chart(fig, use_container_width=True)

        # Growth chart
        st.subheader("Monthly Growth (%)")

        growth_df = df.dropna(subset=["Growth"])

        fig2 = px.bar(
            growth_df,
            x="Month",
            y="Growth",
            color="Growth",
            title="Month-wise Revenue Growth"
        )

        st.plotly_chart(fig2, use_container_width=True)

        # Data table
        st.subheader("Financial Data")

        st.dataframe(
            df[["Month", "Revenue", "Growth"]],
            use_container_width=True
        )

    else:
        st.error(
            "File mein Month aur Revenue columns hone chahiye."
        )

else:
    st.info("Upload your financial data to view Revenue Growth.")