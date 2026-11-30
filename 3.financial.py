import streamlit as st
import pandas as pd

st.subheader("Upload Financial Data")

uploaded_file = st.file_uploader(
    "Upload CSV or Excel File",
    type=["csv", "xlsx"]
)

if uploaded_file is not None:

    try:
        if uploaded_file.name.endswith(".csv"):
            upload_df = pd.read_csv(uploaded_file)
        else:
            upload_df = pd.read_excel(uploaded_file)

        # Normalize column names
        upload_df.columns = (
            upload_df.columns.astype(str)
            .str.strip()
            .str.lower()
            .str.replace(" ", "_")
        )

        # Required columns
        required = ["year", "month", "revenue"]
        missing = [
            col for col in required
            if col not in upload_df.columns
        ]

        if missing:
            st.error(f"Missing columns: {missing}")

        else:
            # Convert numeric values
            for col in required:
                upload_df[col] = pd.to_numeric(
                    upload_df[col], errors="coerce"
                )

            # Validate dates
            upload_df = upload_df.dropna(
                subset=required
            )

            upload_df = upload_df[
                upload_df["year"].between(1900, 2100)
                & upload_df["month"].between(1, 12)
                & (upload_df["month"] % 1 == 0)
                & (upload_df["year"] % 1 == 0)
                & (upload_df["revenue"] >= 0)
            ].copy()

            # Expense columns
            expense_columns = [
                col for col in [
                    "cogs",
                    "operating_expenses",
                    "marketing_spend",
                    "interest_expenses",
                    "depreciation",
                    "other_committed_costs"
                ]
                if col in upload_df.columns
            ]

            for col in expense_columns:
                upload_df[col] = pd.to_numeric(
                    upload_df[col], errors="coerce"
                )

            st.write("Uploaded records:", len(upload_df))
            st.dataframe(upload_df)

            if st.button("Save Uploaded Financial Data"):
                if upload_df.empty:
                    st.error("No valid records found.")
                else:
                    st.session_state["financial_records"] = (
                        upload_df.to_dict("records")
                    )
                    st.success("Financial data uploaded successfully!")

    except Exception as e:
        st.error(f"File processing error: {e}")