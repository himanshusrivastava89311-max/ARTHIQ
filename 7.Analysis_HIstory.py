import streamlit as st
import sqlite3
import pandas as pd
import json
from pathlib import Path

st.title("ARTHIQ - Analysis History")
st.header("Previous Financial Analysis Reports")

HISTORY_DB = (
    Path(__file__).resolve().parent.parent
    / "ARTHIQ_analysis_history.db"
)

business_id = st.session_state.get("business_id")

if not business_id:
    st.error("Please login first.")
    st.stop()

if not HISTORY_DB.exists():
    st.info("No saved analysis history found.")
    st.stop()

conn = sqlite3.connect(HISTORY_DB)

history = pd.read_sql_query(
    """
    SELECT id, created_at, total_revenue,
           total_expenses, total_profit,
           summary_json, records_json
    FROM analysis_history
    WHERE business_id = ?
    ORDER BY id DESC
    """,
    conn,
    params=(str(business_id),)
)

conn.close()

if history.empty:
    st.info("No previous analysis available.")
    st.stop()

st.success(f"{len(history)} saved reports found.")

st.subheader("Previous Reports")
st.write("History columns:", history.columns.tolist())

for _, report in history.iterrows():

    with st.expander(f"Report #{report['id']} - {report['created_at']}"):

        col1, col2, col3 = st.columns(3)

        # Total Revenue
        total_revenue = report["total_revenue"]
        if isinstance(total_revenue, bytes):
            total_revenue = report["total_revenue"]
            if isinstance(total_revenue, bytes):
                try:
                    total_revenue.decode("utf-8")
                except UnicodeDecodeError:
                    total_revenue = 0
try:
    total_revenue = float(total_revenue)
except (ValueError, TypeError):
    total_revenue = 0.0
    col1.metric(
            "total_revenue",
            f"₹{total_revenue:,.2f}"
        )

# Total Expenses
total_expenses = report["total_expenses"]
if isinstance(total_expenses, bytes):
    total_expenses = total_expenses.decode("utf-8")
    total_expenses = float(total_expenses)

    col2.metric(
        "total_expenses",
        f"₹{total_expenses:,.2f}"
        )

    col3.metric(
        "Total Profit",
        f"₹{report['total_profit']:,.2f}"
        )
    summary = json.loads(report["summary_json"])

    st.subheader("Expense Breakdown")
    st.json(summary["expense_breakdown"])

    st.subheader("Complete Financial Records")

    old_records = pd.DataFrame(
        json.loads(report["records_json"])
        )

    st.dataframe(
            old_records,
            use_container_width=True,
            hide_index=True
        )

    csv_data = old_records.to_csv(
            index=False
        ).encode("utf-8")

    st.download_button(
        "Download Previous Report",
        data=csv_data,
        file_name=f"financial_report_{report['id']}.csv",
        mime="text/csv",
        key=f"download_history_{report['id']}"
        )