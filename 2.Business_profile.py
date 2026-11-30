import streamlit as st
import sqlite3
import hashlib
import secrets

# =====================================
# 1. DATABASE SETUP
# =====================================

DB = "ARTHIQ.db"

def get_connection():
    return sqlite3.connect(DB)

conn = get_connection()

conn.execute("""
CREATE TABLE IF NOT EXISTS businesses (
    business_id TEXT UNIQUE,
    password_hash TEXT
)
""")

conn.execute("""
CREATE TABLE IF NOT EXISTS business_profiles (
    business_id TEXT PRIMARY KEY,
    business_name TEXT,
    email TEXT,
    business_scope TEXT,
    industry TEXT,
    business_type TEXT,
    business_model TEXT,
    employees INTEGER DEFAULT 0,
    profile_completed INTEGER DEFAULT 0
)
""")

conn.commit()
conn.close()


# =====================================
# 2. PASSWORD SECURITY
# =====================================

def hash_password(password, salt=None):

    salt = salt or secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()

    return salt + ":" + hashed


def verify_password(password, stored):

    try:
        salt, old_hash = stored.split(":")

        new_hash = hash_password(
            password, salt
        ).split(":")[1]

        return secrets.compare_digest(
            old_hash, new_hash
        )

    except (ValueError, AttributeError):
        return False


# =====================================
# 3. PAGE TITLE
# =====================================

st.title("ARTHIQ")
st.header("Welcome to ARTHIQ")


# =====================================
# 4. SIGN UP AND SIGN IN
# =====================================

if not st.session_state.get("authenticated", False):

    signup_tab, signin_tab = st.tabs(
        ["Sign Up", "Sign In"]
    )

    # ---------------------------------
    # SIGN UP
    # ---------------------------------

    with signup_tab:

        st.subheader("Create Business Account")

        with st.form("signup_form"):

            new_name = st.text_input(
                "Business Name"
            )

            new_id = st.text_input(
                "Create Business ID"
            )

            new_password = st.text_input(
                "Create Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            signup_button = st.form_submit_button(
                "Create Account"
            )

        if signup_button:

            if not all([
                new_name,
                new_id,
                new_password,
                confirm_password
            ]):
                st.error("Please fill all required fields.")

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            elif len(new_password) < 8:
                st.error("Password must be at least 8 characters.")

            else:

                conn = get_connection()

                try:

                    conn.execute(
                        """
                        INSERT INTO businesses
                        (business_id, password_hash)
                        VALUES (?, ?)
                        """,
                        (
                            new_id.strip(),
                            hash_password(new_password)
                        )
                    )

                    conn.execute(
                        """
                        INSERT INTO business_profiles
                        (business_id, business_name)
                        VALUES (?, ?)
                        """,
                        (
                            new_id.strip(),
                            new_name.strip()
                        )
                    )

                    conn.commit()

                    st.success(
                        "Account Created Successfully!"
                    )

                    st.info(
                        "Your account has been created. "
                        "Please Sign In to continue."
                    )

                except sqlite3.IntegrityError:

                    st.error(
                        "Business ID already exists."
                    )

                finally:
                    conn.close()


    # ---------------------------------
    # SIGN IN
    # ---------------------------------

    with signin_tab:

        st.subheader("Business Login")

        with st.form("signin_form"):

            login_id = st.text_input(
                "Business ID"
            )

            login_password = st.text_input(
                "Password",
                type="password"
            )

            signin_button = st.form_submit_button(
                "Sign In"
            )

        if signin_button:

            if not login_id or not login_password:

                st.error(
                    "Please enter Business ID and Password."
                )

            else:

                conn = get_connection()

                user = conn.execute(
                    """
                    SELECT business_id, password_hash
                    FROM businesses
                    WHERE business_id = ?
                    """,
                    (login_id.strip(),)
                ).fetchone()

                conn.close()

                if user and verify_password(
                    login_password, user[1]
                ):

                    st.session_state["authenticated"] = True

                    st.session_state["business_id"] = user[0]

                    st.success("Login Successful!")

                    st.rerun()

                else:

                    st.error(
                        "Invalid Business ID or Password."
                    )


# =====================================
# 5. BUSINESS PROFILE FORM
# =====================================

if st.session_state.get("authenticated", False):

    business_id = st.session_state["business_id"]

    st.success(
        "Welcome! Complete your Business Profile."
    )

    conn = get_connection()

    profile = conn.execute(
        """
        SELECT business_name, email, business_scope,
               industry, business_type, business_model,
               employees, profile_completed
        FROM business_profiles
        WHERE business_id = ?
        """,
        (business_id,)
    ).fetchone()

    conn.close()

    if profile:

        saved_name = profile[0] or ""
        saved_email = profile[1] or ""
        saved_scope = profile[2] or "New Business"
        saved_industry = profile[3] or "Food & Beverages"
        saved_type = profile[4] or "Product-based"
        saved_model = profile[5] or "B2C"
        saved_employees = profile[6] or 0

    else:

        saved_name = ""
        saved_email = ""
        saved_scope = "New Business"
        saved_industry = "Food & Beverages"
        saved_type = "Product-based"
        saved_model = "B2C"
        saved_employees = 0


    st.subheader("Business Profile Information")

    with st.form("business_profile_form"):

        business_name = st.text_input(
            "Business Name",
            value=saved_name
        )

        email = st.text_input(
            "Email",
            value=saved_email
        )

        business_scope = st.radio(
            "Business Stage",
            ["New Business", "Existing Business"],
            index=(
                0 if saved_scope == "New Business" else 1
            ),
            horizontal=True
        )

        industries = [
            "Food & Beverages",
            "Retail & Wholesale",
            "E-commerce",
            "Technology / IT",
            "Manufacturing",
            "Healthcare",
            "Education",
            "Agriculture",
            "Travel & Hospitality",
            "Professional Services"
        ]

        industry = st.selectbox(
            "Industry",
            industries,
            index=(
                industries.index(saved_industry)
                if saved_industry in industries else 0
            )
        )

        business_types = [
            "Product-based",
            "Service-based",
            "Both"
        ]

        business_type = st.selectbox(
            "Business Type",
            business_types,
            index=(
                business_types.index(saved_type)
                if saved_type in business_types else 0
            )
        )

        business_models = [
            "B2C",
            "B2B",
            "D2C",
            "B2B and B2C",
            "Other"
        ]

        business_model = st.selectbox(
            "Business Model",
            business_models,
            index=(
                business_models.index(saved_model)
                if saved_model in business_models else 0
            )
        )

        employees = st.number_input(
            "Employees",
            min_value=0,
            value=int(saved_employees)
        )

        profile_submitted = st.form_submit_button(
            "Save Profile"
        )

    if profile_submitted:

        if not business_name.strip():

            st.error("Please enter Business Name.")

        else:

            conn = get_connection()

            conn.execute(
                """
                INSERT INTO business_profiles
                (
                    business_id, business_name, email,
                    business_scope, industry, business_type,
                    business_model, employees, profile_completed
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)

                ON CONFLICT(business_id) DO UPDATE SET
                    business_name = excluded.business_name,
                    email = excluded.email,
                    business_scope = excluded.business_scope,
                    industry = excluded.industry,
                    business_type = excluded.business_type,
                    business_model = excluded.business_model,
                    employees = excluded.employees,
                    profile_completed = 1
                """,
                (
                    business_id,
                    business_name,
                    email,
                    business_scope,
                    industry,
                    business_type,
                    business_model,
                    employees
                )
            )

            conn.commit()
            conn.close()

            st.session_state["profile_saved"] = True

            st.success("Business Profile Saved Successfully!")


    # ---------------------------------
    # CONTINUE TO NEXT PAGE
    # ---------------------------------

    if st.session_state.get("profile_saved", False):

        if st.button(
            "Continue to Financial Overview",
            key="continue_financial"
        ):

            st.switch_page(
                "Pages/4.Financial_Overview.py"
            )

    # ---------------------------------
    # LOGOUT
    # ---------------------------------

    if st.button("Logout", key="business_profile_logout_button"):

        st.session_state["authenticated"] = False
        st.session_state.pop("business_id", None)
        st.session_state.pop("profile_saved", None)

        st.rerun()