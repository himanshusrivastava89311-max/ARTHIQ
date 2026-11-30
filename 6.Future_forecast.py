
import streamlit as st
import pandas as pd
import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.title("🔮 Future Financial Forecast")

st.caption(
    "Analyze historical financial performance "
    "and estimate future revenue, expenses and profit."
)

# =====================================================
# 2. LOAD FINANCIAL RECORDS
# =====================================================

records = st.session_state.get("financial_records", [])

if records is None:
    st.warning("Please add financial records first.")
    st.stop()

if isinstance(records, pd.DataFrame):
    df = records.copy()
else:
    df = pd.DataFrame(records)

if df.empty:
    st.warning("No financial records found.")
    st.info("Please upload or add financial records first.")
    st.stop()

# =====================================================
# 3. CLEAN COLUMN NAMES
# =====================================================

df.columns = (
    df.columns.astype(str)
    .str.strip()
    .str.lower()
    .str.replace(r"[\s\-/]+", "_", regex=True)
)

st.write("Available Dataset Columns:", df.columns.tolist())

# =====================================================
# 4. NUMERIC CONVERSION FUNCTION
# =====================================================

def clean_numeric(series):

    cleaned = (
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("₹", "", regex=False)
        .str.replace("$", "", regex=False)
        .str.replace("INR", "", regex=False)
        .str.strip()
    )

    # Convert accounting-style negative values
    cleaned = cleaned.str.replace(
        r"^\((.*)\)$", r"-\1", regex=True
    )

    return pd.to_numeric(cleaned, errors="coerce")


# =====================================================
# 5. IDENTIFY DATE
# =====================================================

if "date" in df.columns:

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce"
    )

elif "year" in df.columns and "month" in df.columns:

    df["year"] = pd.to_numeric(
        df["year"], errors="coerce"
    )

    df["month"] = pd.to_numeric(
        df["month"], errors="coerce"
    )

    df = df.dropna(
        subset=["year", "month"]
    ).copy()

    df["date"] = pd.to_datetime(
        dict(
            year=df["year"].astype(int),
            month=df["month"].astype(int),
            day=1
        ),
        errors="coerce"
    )

else:

    st.error(
        "Dataset must contain either a date column "
        "or both year and month columns."
    )
    st.stop()

# =====================================================
# 6. VALIDATE REVENUE
# =====================================================

if "revenue" not in df.columns:

    st.error("Revenue column not found.")
    st.write("Available columns:", df.columns.tolist())
    st.stop()

df["revenue"] = clean_numeric(
    df["revenue"]
)

df = df.dropna(
    subset=["date", "revenue"]
).copy()

df = df[
    (df["date"].dt.year >= 1900)
    & (df["date"].dt.year <= 2200)
].copy()

if df.empty:
    st.error("No valid financial records available.")
    st.stop()

df = df.sort_values("date")

# =====================================================
# 7. IDENTIFY EXPENSE COLUMNS
# =====================================================

expense_components = [
    "salary",
    "rent",
    "marketing",
    "marketing_spend",
    "electricity",
    "transport",
    "other_expenses",
    "cogs",
    "operating_expenses",
    "interest_expenses",
    "depreciation",
    "other_committed_costs",
    "insurance",
    "maintenance",
    "utilities",
    "wages",
    "payroll",
    "tax",
    "fuel",
    "packaging"
]

if "total_expenses" in df.columns:

    df["total_expenses"] = clean_numeric(
        df["total_expenses"]
    ).fillna(0)

    expense_columns = ["total_expenses"]

elif "expenses" in df.columns:

    df["total_expenses"] = clean_numeric(
        df["expenses"]
    ).fillna(0)

    expense_columns = ["expenses"]

else:

    expense_columns = [
        col for col in expense_components
        if col in df.columns
    ]

    additional_columns = [
        col for col in df.columns
        if (
            "expense" in col
            or "cost" in col
        )
        and col not in expense_columns
        and col not in [
            "revenue",
            "total_expenses"
        ]
    ]

    expense_columns = list(
        dict.fromkeys(
            expense_columns + additional_columns
        )
    )

    if not expense_columns:

        st.error("No expense columns found.")

        st.write(
            "Available columns:",
            df.columns.tolist()
        )

        st.stop()

    for col in expense_columns:

        df[col] = clean_numeric(
            df[col]
        ).fillna(0)

    df["total_expenses"] = df[
        expense_columns
    ].sum(axis=1)

st.success("Expense columns detected successfully.")

st.write("Detected Expense Columns:", expense_columns)

# =====================================================
# 8. CREATE MONTHLY PERIOD
# =====================================================

df["month_period"] = (
    df["date"].dt.to_period("M")
)

# =====================================================
# 9. MONTHLY FINANCIAL AGGREGATION
# =====================================================

monthly = (
    df.groupby("month_period", as_index=False)
    .agg(
        revenue=("revenue", "sum"),
        total_expenses=("total_expenses", "sum"),
        records_count=("revenue", "size")
    )
)

monthly["date"] = (
    monthly["month_period"].dt.to_timestamp()
)

monthly = monthly.sort_values(
    "date"
).reset_index(drop=True)

monthly["profit"] = (
    monthly["revenue"]
    - monthly["total_expenses"]
)

if monthly.empty:

    st.error("Monthly financial data is empty.")
    st.stop()

# =====================================================
# 10. DATA VALIDATION
# =====================================================

st.subheader("🔍 Monthly Data Validation")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Records",
    len(df)
)

col2.metric(
    "Available Months",
    len(monthly)
)

col3.metric(
    "Duplicate Month Groups",
    int((monthly["records_count"] > 1).sum())
)

if len(monthly) < 4:

    st.warning(
        f"Only {len(monthly)} unique months are available "
        "in your source data. Four different historical "
        "months cannot be displayed until more months "
        "are added."
    )

# =====================================================
# 11. HISTORICAL MONTH SELECTOR
# =====================================================

st.subheader("📅 Select Historical Months")

monthly["month_label"] = (
    monthly["date"].dt.strftime("%B %Y")
    )

all_month = [
    "January", "February", "March", "April",
    "May", "June", "July", "August",
    "September", "October", "November", "December"
]

# Ensure date is correctly created from year and month
records = pd.DataFrame(records)
records["year"] = pd.to_numeric(records["year"], errors="coerce")
records["month"] = pd.to_numeric(records["month"], errors="coerce")

records = records.dropna(subset=["year", "month"]).copy()

records["year"] = records["year"].astype(int)
records["month"] = records["month"].astype(int)

records = records[
    records["month"].between(1, 12)
].copy()

records["date"] = pd.to_datetime(
    dict(
        year=records["year"],
        month=records["month"],
        day=1
    ),
    errors="coerce"
)

records = records.dropna(subset=["date"])
# Ensure required columns exist
if "total_expenses" not in records.columns:
    if "expenses" in records.columns:
        records["total_expenses"] = records["expenses"]
    elif "expense" in records.columns:
        records["total_expenses"] = records["expense"]
    else:
        records["total_expenses"] = 0

if "Profit" not in records.columns:
    records["Profit"] = records["revenue"] - records["total_expenses"]
# Monthly data
monthly = records.groupby(
    ["year", "month"], as_index=False
).agg(
    revenue=("revenue", "sum"),
    total_expenses=("total_expenses", "sum")
)

monthly["profit"] = monthly["revenue"] - monthly["total_expenses"]
monthly["month_label"] = monthly["month"].map(
    lambda m: all_month[int(m) - 1]
)

# Always show all 12 months in selector
st.subheader("📅 Select Historical Months")

selected_months = st.multiselect(
    "Choose months to display",
    options=all_month,
    default=all_month[:3],
    key="historical_month_selector"
)

# Convert selected month names to numbers
selected_month_numbers = [
    all_month.index(m) + 1
    for m in selected_months
]

# Filter using month numbers
selected_data = monthly[
    monthly["month"].isin(selected_month_numbers)
].copy()

st.write("Selected Months:", len(selected_months))
st.write("Available Unique Months:", monthly["month"].nunique())
    

# =====================================================
# 12. HISTORICAL FINANCIAL SUMMARY
# =====================================================

st.subheader("📊 Historical Financial Summary")

c1, c2, c3 = st.columns(3)

c1.metric(
    "Total Revenue",
    f"₹{selected_data['revenue'].sum():,.2f}"
)

c2.metric(
    "Total Expenses",
    f"₹{selected_data['total_expenses'].sum():,.2f}"
)

c3.metric(
    "Total Profit/Loss",
    f"₹{selected_data['profit'].sum():,.2f}"
)

# =====================================================
# 13. HISTORICAL DATA TABLE
# =====================================================

st.subheader("📋 Monthly Revenue & Expenses")
historical_columns = [
    "year",
    "month",
    "revenue",
    "total_expenses",
    "Profit/loss",
    "records_count"
]
# Ensure required columns exist
if "Profit" not in selected_data.columns:
    selected_data["Profit"] = (
        selected_data["revenue"] - selected_data["total_expenses"]
    )

if "records_count" not in selected_data.columns:
    selected_data["records_count"] = 1

# Create historical table
# Create historical table

historical_table = selected_data[
    ["year", "month", "revenue", "total_expenses", "Profit", "records_count"]
].copy()

historical_table = historical_table.rename(columns={
    "year": "Year",
    "month": "Month",
    "revenue": "Revenue",
    "total_expenses": "Expenses",
    "Profit": "Profit/Loss",
    "records_count": "Records Count"
})

st.dataframe(
    historical_table,
    use_container_width=True,
    hide_index=True
)
# =====================================================
# 14. HISTORICAL REVENUE CHART
# =====================================================

# =====================================================
# 16. HISTORICAL PROFIT CHART
# =====================================================

st.subheader("💹 Historical Profit/Loss Trend")

profit_chart = selected_data.set_index(
    "month_label"
)[["Profit"]]

st.line_chart(profit_chart)
# =====================================================
# 15. HISTORICAL EXPENSE CHART
# =====================================================

st.subheader("💸 Historical Expense Trend")

expense_chart = selected_data.set_index(
    "month_label"
)[["total_expenses"]]

st.line_chart(expense_chart)

# =====================================================
# 16. HISTORICAL PROFIT CHART
# =====================================================

st.subheader("💹 Historical Profit/Loss Trend")

profit_chart = selected_data.set_index(
    "month_label"
)[["profit"]]

st.line_chart(profit_chart)

# =====================================================
# 17. MONTHLY GROWTH CALCULATION
# =====================================================

def calculate_growth(series):

    growth = (
        series.pct_change()
        .replace(
            [np.inf, -np.inf],
            np.nan
        )
        .dropna()
    )

    if growth.empty:
        return 0.0

    return float(
        growth.tail(6).median()
    )


revenue_growth = calculate_growth(
    monthly["revenue"]
)

expense_growth = calculate_growth(
    monthly["total_expenses"]
)

revenue_growth = float(
    np.clip(
        revenue_growth,
        -0.50,
        0.50
    )
)

expense_growth = float(
    np.clip(
        expense_growth,
        -0.50,
        0.50
    )
)

# =====================================================
# 18. GROWTH RATE DISPLAY
# =====================================================

st.subheader("📈 Historical Growth Rate")

c1, c2 = st.columns(2)

c1.metric(
    "Monthly Revenue Growth",
    f"{revenue_growth * 100:.2f}%"
)

c2.metric(
    "Monthly Expense Growth",
    f"{expense_growth * 100:.2f}%"
)

# =====================================================
# 19. FORECAST FUNCTION
# =====================================================

def forecast_values(series, periods=12):

    series = pd.Series(
        series,
        dtype=float
    ).reset_index(drop=True)

    series = series.replace(
        [np.inf, -np.inf],
        np.nan
    ).fillna(0)

    if len(series) == 0:

        return pd.Series(
            [0.0] * periods
        )

    if len(series) == 1:

        last_value = max(
            0,
            float(series.iloc[-1])
        )

        return pd.Series(
            [last_value] * periods
        )

    try:

        if len(series) >= 3:

            model = ExponentialSmoothing(
                series,
                trend="add",
                damped_trend=True,
                seasonal=None,
                initialization_method="estimated"
            )

            fitted_model = model.fit()

            predictions = fitted_model.forecast(
                periods
            )

            predictions = pd.Series(
                predictions
            ).reset_index(drop=True)

        else:

            # Linear trend for two observations

            x = np.arange(len(series))

            slope, intercept = np.polyfit(
                x,
                series.values,
                1
            )

            future_x = np.arange(
                len(series),
                len(series) + periods
            )

            predictions = pd.Series(
                intercept + slope * future_x
            )

        return (
            predictions
            .clip(lower=0)
            .reset_index(drop=True)
        )

    except Exception as error:

        st.warning(
            f"Forecast fallback: {error}"
        )

        last_value = max(
            0,
            float(series.iloc[-1])
        )

        return pd.Series(
            [last_value] * periods
        )

# =====================================================
# 20. SELECT FORECAST PERIOD
# =====================================================

st.subheader("🔮 Select Future Forecast Period")

forecast_period = st.selectbox(
    "Choose Forecast Months",
    [3, 4, 6, 12],
    index=3
)

# =====================================================
# 21. REVENUE FORECAST
# =====================================================

st.subheader("💰 Future Revenue Forecast")

future_revenue = forecast_values(
    monthly["revenue"],
    periods=forecast_period
)

# =====================================================
# 22. EXPENSE FORECAST
# =====================================================

st.subheader("💸 Future Expense Forecast")

future_expenses = forecast_values(
    monthly["total_expenses"],
    periods=forecast_period
)

# =====================================================
# 23. GENERATE FUTURE DATES
# =====================================================
# Ensure date column exists
if "date" not in monthly.columns:
    if "year" in monthly.columns and "month" in monthly.columns:
        monthly["date"] = pd.to_datetime(
            monthly["year"].astype(str) + "-" +
            monthly["month"].astype(str).str.zfill(2) + "-01",
            errors="coerce"
        )
    else:
        st.error("Date column could not be created. Check monthly columns.")
        st.write(monthly.columns.tolist())
        st.stop()

monthly = monthly.sort_values("date").reset_index(drop=True)
future_dates = pd.date_range(
    start=(
        monthly["date"].iloc[-1]
        + pd.offsets.MonthBegin(1)
    ),
    periods=forecast_period,
    freq="MS"
)

# =====================================================
# 24. CREATE FORECAST DATAFRAME
# =====================================================

forecast_df = pd.DataFrame({

    "Future Month": future_dates.strftime(
        "%B %Y"
    ),

    "Estimated Revenue": (
        future_revenue.round(2)
    ),

    "Estimated Expenses": (
        future_expenses.round(2)
    )

})

forecast_df["Estimated Profit/Loss"] = (
    forecast_df["Estimated Revenue"]
    - forecast_df["Estimated Expenses"]
).round(2)

# =====================================================
# 25. FORECAST SUMMARY
# =====================================================

st.subheader("📊 Financial Forecast Summary")

total_revenue = (
    forecast_df["Estimated Revenue"].sum()
)

total_expenses = (
    forecast_df["Estimated Expenses"].sum()
)

total_profit = (
    forecast_df["Estimated Profit/Loss"].sum()
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Estimated Revenue",
    f"₹{total_revenue:,.2f}"
)

c2.metric(
    "Estimated Expenses",
    f"₹{total_expenses:,.2f}"
)

c3.metric(
    "Estimated Profit/Loss",
    f"₹{total_profit:,.2f}"
)

# =====================================================
# 26. FUTURE REVENUE TREND
# =====================================================

st.subheader("📈 Future Revenue Trend")

future_revenue_chart = forecast_df.set_index(
    "Future Month"
)[
    ["Estimated Revenue"]
]

st.line_chart(
    future_revenue_chart
)

# =====================================================
# 27. FUTURE EXPENSE TREND
# =====================================================

st.subheader("📉 Future Expense Trend")

future_expense_chart = forecast_df.set_index(
    "Future Month"
)[
    ["Estimated Expenses"]
]

st.line_chart(
    future_expense_chart
)

# =====================================================
# 28. FUTURE PROFIT TREND
# =====================================================

st.subheader("💹 Future Profit/Loss Trend")

future_profit_chart = forecast_df.set_index(
    "Future Month"
)[
    ["Estimated Profit/Loss"]
]

st.line_chart(
    future_profit_chart
)

# =====================================================
# 29. FORECAST TABLE
# =====================================================

st.subheader("📅 Monthly Forecast Details")

st.dataframe(
    forecast_df,
    use_container_width=True,
    hide_index=True
)

# =====================================================
# 30. DOWNLOAD FORECAST
# =====================================================

csv_data = forecast_df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="📥 Download Forecast Report",
    data=csv_data,
    file_name="financial_forecast.csv",
    mime="text/csv"
)

# =====================================================
# 31. DOWNLOAD HISTORICAL DATA
# =====================================================

historical_csv = historical_table.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="📥 Download Historical Report",
    data=historical_csv,
    file_name="historical_financial_report.csv",
    mime="text/csv"
)

# =====================================================
# 32. FINAL INFORMATION
# =====================================================

st.divider()

st.subheader("ℹ️ Forecast Information")

st.write("""
- Historical records are grouped by year and month.
- Selected months are displayed separately.
- Revenue and expenses are aggregated independently.
- Forecasting uses all available historical months.
- Revenue and expenses are forecast separately.
- Profit/Loss = Estimated Revenue - Estimated Expenses.
- Holt's Exponential Smoothing is used when enough
  historical observations are available.
- Forecast values are statistical estimates.
""")

st.caption(
    "ARTHIQ Financial Forecast | Statistical Forecasting Engine"
)
