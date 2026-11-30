import streamlit as st
import sqlite3
st.set_page_config(
    page_title="ARTHIQ - AI Business Manager",
    page_icon="📊",
    layout="wide"
)
DB = "ARTHIQ.db"

def create_financial_table():

    conn = sqlite3.connect(DB)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS financial_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id TEXT NOT NULL,
        year INTEGER NOT NULL,
        month INTEGER NOT NULL,
        revenue REAL,
        cogs REAL,
        operating_expenses REAL,
        marketing_spend REAL,
        interest_expenses REAL,
        depreciation REAL,
        other_committed_costs REAL,
        customers INTEGER,
        sales_units INTEGER,
        tax_rate REAL,
        UNIQUE(business_id, year, month)
    )
    """)

    conn.commit()
    conn.close()

create_financial_table()

# Initialize login session
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

# --------------------------------
# LOGIN NOT DONE: ONLY LOGIN PAGE
# --------------------------------

if not st.session_state["authenticated"]:

    pg = st.navigation([
        st.Page(
            "Pages/2.Business_profile.py",
            title="Sign Up / Sign In",
            icon="🔐",
            default=True
        )
    ])
    pg.run()

# --------------------------------
# LOGIN SUCCESSFUL: OPEN ALL PAGES
# --------------------------------

else:

    with st.sidebar:
        st.success(
            f"Logged in: {st.session_state.get('business_id', '')}"
        )

        if st.button("Logout", key="logout_button"):
            st.session_state["authenticated"] = False
            st.session_state.pop("business_id", None)
            st.rerun()

    pg = st.navigation([
        st.Page("Pages/1.Dashboard.py", title="Dashboard", icon="🏠"),
        st.Page("Pages/2.Business_profile.py",title="Business Profile",icon="💎"),
        st.Page("Pages/3.financial.py", title="Financial Data", icon="💰"),
        st.Page("Pages/4.Financial_Overview.py", title="Financial Overview", icon="📊"),
        st.Page("Pages/5.Business_risk.py", title="Business Risk", icon="⚠️"),
        st.Page("Pages/6.Future_forecast.py", title="Future Forecast", icon="🔮"),
        st.Page("Pages/7.Analysis_History.py",title="Analysis History",icon="📚"),
        st.Page("Pages/8.Business_Health_score.py",title="Business Health",icon="💎")
    ])
    pg.run()
        