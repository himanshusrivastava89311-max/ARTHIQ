import streamlit as st
import pandas as pd
import sqlite3
import json
from datetime import datetime
from pathlib import Path

records = st.session_state.get("financial_records", [])
records = pd.DataFrame(records)

numeric_cols = [
    "revenue",
    "cogs",
    "operating_expenses",
    "marketing_spend",
    "interest_expenses",
    "depreciation",
    "other_committed_costs"
]
if "financial_records" not in st.session_state:
    st.session_state.financial_records = pd.DataFrame(
        columns=numeric_cols
    )

for col in numeric_cols:
    if col not in records.columns:
        records[col] = 0
    records[col] = pd.to_numeric(records[col], errors="coerce").fillna(0)
# ---------------------------------
# 1. Load Financial Records
# ---------------------------------

if "financial_records" not in st.session_state:
    st.session_state["financial_records"] = []

records = st.session_state["financial_records"]

# Convert records into DataFrame
if isinstance(records, list):
    records = pd.DataFrame(records)
elif isinstance(records, pd.DataFrame):
    records = records.copy()
else:
    records = pd.DataFrame()
# 2. Empty Data Check

if records.empty:

    st.warning(
        "No financial records available. "
        "Please upload and save financial data "
        "from Financial Data page."
    )

else:


    # 3. Clean Financial Data

    if "month" in records.columns:
        records["month"] = pd.to_datetime(
            records["month"],
            errors="coerce"
        )


    numeric_columns = [
        "revenue",
        "cogs",
        "operating_expenses",
        "marketing_spend",
        "interest_expenses",
        "depreciation",
        "other_committed_costs",
        "customers",
        "sales_units",
        "tax_rate"
    ]

    for col in numeric_columns:
        if col not in records.columns:
            records[col] = 0
            records[col] = pd.to_numeric(
            records[col],
            errors="coerce"
            ).fillna(0)
            # 4. Calculate Expenses
           # 4. Calculate Expenses
expense_cols = [
    "cogs",
    "operating_expenses",
    "marketing_spend",
    "interest_expenses",
    "depreciation",
    "other_committed_costs"
]

for col in numeric_cols:
    if col in records.columns:
        records[col] = pd.to_numeric(
            records[col], errors="coerce"
        )
    else:
        records[col] = 0

records["Total Expenses"] = records[expense_cols].sum(axis=1)
    
    # 5. Calculate Profit/loss
records["Profit"]=(
    records["revenue"]-records["Total Expenses"]
)


    # 6. Financial KPI Cards

total_revenue = records["revenue"].sum()
total_expenses = records["Total Expenses"].sum()
total_profit = records["Profit"].sum()

st.subheader("💰 Financial KPIs")

col1, col2, col3 = st.columns(3)

col1.metric(
        "Total Revenue",
        f"₹{total_revenue:,.0f}"
    )

col2.metric(
        "Total Expenses",
        f"₹{total_expenses:,.0f}"
    )

col3.metric(
        "Total Profit",
        f"₹{total_profit:,.0f}"
    )

st.divider()

    # ---------------------------------
    # 7. Revenue & Profit Chart
    # ---------------------------------
chart_records = records.copy()
# Convert year and month into proper date
records["date"] = pd.to_datetime(
    dict(
        year=records["year"].astype(int),
        month=records["month"].astype(int),
        day=1
    )
)

# Sort by date
records = records.sort_values("date")

# Calculate profit
st.write("Available columns:", records.columns.tolist())
records["Profit"] = records["revenue"] - records["Total Expenses"]

# Revenue & Profit Trend
st.subheader("📈 Revenue & Profit Trend")

trend_data = records.groupby("date")[["revenue", "Total Expenses", "Profit"]].sum().reset_index()

st.line_chart(
    trend_data.set_index("date")[["revenue", "Profit"]]
    )
st.dataframe(trend_data, use_container_width=True)
# 8. Expense Breakdown
st.subheader("📉 Expense Breakdown")
expense_data = pd.DataFrame({
        "Expense": [
            "COGS",
            "Operating Expenses",
            "Marketing Spend",
            "Interest Expenses",
            "Depreciation",
            "Other Costs"
        ],
        "Amount": [
            records["cogs"].sum(),
            records["operating_expenses"].sum(),
            records["marketing_spend"].sum(),
            records["interest_expenses"].sum(),
            records["depreciation"].sum(),
            records["other_committed_costs"].sum()
        ]
    })
st.bar_chart(
        expense_data.set_index("Expense")
    )

st.divider()

    
    # 9. Financial Records Table

st.subheader("📋 Financial Records")

st.dataframe(
        records,
        use_container_width=True,
        hide_index=True
    )

    # ---------------------------------
    # 10. Download Report
    # ---------------------------------

csv_data = records.to_csv(
        index=False
    ).encode("utf-8")
st.download_button(
        label="📥 Download Financial Report",
        data=csv_data,
        file_name="financial_report.csv",
        mime="text/csv",
        key="download_financial_report"
    )
    # =====================================
# 11. SAVE COMPLETE FINANCIAL ANALYSIS
# =====================================

HISTORY_DB = (
    Path(__file__).resolve().parent.parent / "ARTHIQ_analysis_history.db"
)


def create_history_table():
    conn = sqlite3.connect(HISTORY_DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            Total_revenue REAL,
            Total Expenses REAL,
            total_profit REAL,
            summary_json TEXT,
            records_json TEXT
        )
    """)
    conn.commit()
    conn.close()


create_history_table()

st.divider()
st.subheader("Save Financial Analysis")

if st.button("Save Complete Analysis", key="save_financial_analysis"):

    business_id = st.session_state.get("business_id")

    if not business_id:
        st.error("Please login with your Business ID first.")

    elif records.empty:
        st.warning("No financial records available to save.")

    else:
        expense_breakdown = {
            "COGS": float(records["cogs"].sum()),
            "Operating Expenses": float(records["operating_expenses"].sum()),
            "Marketing Spend": float(records["marketing_spend"].sum()),
            "Interest Expenses": float(records["interest_expenses"].sum()),
            "Depreciation": float(records["depreciation"].sum()),
            "Other Costs": float(records["other_committed_costs"].sum())
        }

        summary = {
            "total_revenue": float(total_revenue),
            "total_expenses": float(total_expenses),
            "total_profit": float(total_profit),
            "expense_breakdown": expense_breakdown
        }

        records_json = records.to_json(
            orient="records",
            date_format="iso"
        )

        conn = sqlite3.connect(HISTORY_DB)

        conn.execute("""
            INSERT INTO analysis_history (
                business_id,
                created_at,
                total_revenue,
                total_expenses,
                total_profit,
                summary_json,
                records_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            str(business_id),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            total_revenue,
            total_expenses,
            total_profit,
            json.dumps(summary),
            records_json
        ))

        conn.commit()
        conn.close()

        st.success("Complete Financial Analysis saved successfully!")