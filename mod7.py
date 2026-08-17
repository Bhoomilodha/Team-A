import streamlit as st
import pandas as pd
import ollama
import plotly.express as px
import sqlite3
import hashlib
import secrets
import json
import re
import uuid

from datetime import date, timedelta, datetime


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="AI4I2020 Predictive Maintenance",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================================
# CONFIGURATION
# ==========================================================

OLLAMA_MODEL = "llama3.2"
OLLAMA_HOST = "http://127.0.0.1:11434"

DATASET_PATH = r"D:\Infosys\New folder\ai4i2020.csv"
DATABASE_PATH = "maintenance.db"


# ==========================================================
# DATABASE
# ==========================================================

@st.cache_resource
def get_connection():
    """
    Create one reusable SQLite connection for the Streamlit app.
    """

    connection = sqlite3.connect(
        DATABASE_PATH,
        check_same_thread=False
    )

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


conn = get_connection()


def initialize_database():
    """
    Create all required application tables.
    """

    cursor = conn.cursor()

    # ------------------------------------------------------
    # USERS
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # ------------------------------------------------------
    # NORMAL WORK ORDERS
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS work_orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id TEXT NOT NULL,
            machine_type TEXT,
            issue TEXT,
            priority TEXT,
            assigned_to TEXT,
            status TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # ------------------------------------------------------
    # PREVENTIVE MAINTENANCE SCHEDULE
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pm_schedule(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            machine_id TEXT NOT NULL,
            next_maintenance TEXT NOT NULL,
            frequency TEXT NOT NULL,
            technician TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # ------------------------------------------------------
    # PREVENTIVE WORK ORDERS
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pm_workorders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            work_order TEXT UNIQUE NOT NULL,
            machine_id TEXT,
            priority TEXT,
            status TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # ------------------------------------------------------
    # MAINTENANCE HISTORY
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS maintenance_history(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            machine_id TEXT,
            maintenance_date TEXT,
            technician TEXT,
            remarks TEXT,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()


initialize_database()


# ==========================================================
# PASSWORD HASHING
# ==========================================================

def hash_password(password):
    """
    Secure password hashing using PBKDF2-HMAC-SHA256.
    """

    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000
    ).hex()

    return f"PBKDF2${salt}${password_hash}"


def verify_password(password, stored_password):
    """
    Verify both current PBKDF2 passwords and old SHA-256
    passwords for backward compatibility.
    """

    if not stored_password:
        return False

    # New PBKDF2 password
    if stored_password.startswith("PBKDF2$"):

        try:
            parts = stored_password.split("$")

            if len(parts) != 3:
                return False

            _, salt, saved_hash = parts

            password_hash = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt.encode("utf-8"),
                100_000
            ).hex()

            return secrets.compare_digest(
                password_hash,
                saved_hash
            )

        except Exception:
            return False

    # Legacy SHA-256
    legacy_hash = hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()

    return secrets.compare_digest(
        legacy_hash,
        stored_password
    )


# ==========================================================
# USER MANAGEMENT
# ==========================================================

def register_user(username, password):

    username = username.strip()

    if not username or not password:
        return False

    try:

        conn.execute(
            """
            INSERT INTO users
            (username, password, created_at)
            VALUES (?, ?, ?)
            """,
            (
                username,
                hash_password(password),
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            )
        )

        conn.commit()

        return True

    except sqlite3.IntegrityError:

        return False


def login_user(username, password):

    result = conn.execute(
        """
        SELECT password
        FROM users
        WHERE username = ?
        """,
        (username.strip(),)
    ).fetchone()

    if result is None:
        return False

    return verify_password(
        password,
        result[0]
    )


# ==========================================================
# OLLAMA CLIENT
# ==========================================================

@st.cache_resource
def get_ollama_client():

    try:

        return ollama.Client(
            host=OLLAMA_HOST
        )

    except Exception:

        return None


ollama_client = get_ollama_client()


def check_ollama_model():
    """
    Check whether Ollama is reachable and whether the requested
    model is installed.
    """

    if ollama_client is None:
        return (
            False,
            "Ollama client could not be initialized."
        )

    try:

        response = ollama_client.list()

        installed_models = []

        models = getattr(
            response,
            "models",
            []
        )

        for model in models:

            model_name = None

            # New Ollama Python API objects
            if hasattr(model, "model"):
                model_name = model.model

            # Dictionary response compatibility
            elif isinstance(model, dict):
                model_name = (
                    model.get("model")
                    or model.get("name")
                )

            if model_name:
                installed_models.append(
                    str(model_name)
                )

        exact_match = (
            OLLAMA_MODEL in installed_models
        )

        tagged_match = any(
            model.split(":")[0] == OLLAMA_MODEL
            for model in installed_models
        )

        if exact_match or tagged_match:

            return True, None

        return (
            False,
            (
                f"Model '{OLLAMA_MODEL}' is not installed.\n\n"
                f"Installed models: {installed_models}\n\n"
                f"Run:\n"
                f"ollama pull {OLLAMA_MODEL}"
            )
        )

    except Exception as e:

        return (
            False,
            (
                f"Unable to connect to Ollama at "
                f"{OLLAMA_HOST}.\n\n"
                f"Error: {e}\n\n"
                f"Make sure Ollama is running."
            )
        )


def ask_ollama(prompt, json_mode=False):
    """
    Send a prompt to Ollama.

    json_mode=True requests a JSON response.
    """

    if ollama_client is None:
        return (
            None,
            "Ollama client could not be initialized."
        )

    try:

        kwargs = {
            "model": OLLAMA_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }

        if json_mode:
            kwargs["format"] = "json"

        response = ollama_client.chat(
            **kwargs
        )

        message = response.get(
            "message",
            {}
        )

        content = message.get(
            "content"
        )

        if not content:
            return (
                None,
                "Ollama returned an empty response."
            )

        return content, None

    except Exception as e:

        error_text = str(e)

        if "404" in error_text:

            return (
                None,
                (
                    f"Ollama model '{OLLAMA_MODEL}' "
                    f"was not found.\n\n"
                    f"Run:\n"
                    f"ollama pull {OLLAMA_MODEL}"
                )
            )

        return None, error_text


# ==========================================================
# DATASET LOADING
# ==========================================================

@st.cache_data
def load_data(path):

    data = pd.read_csv(path)

    # Strip whitespace from original names
    data.columns = (
        data.columns
        .astype(str)
        .str.strip()
    )

    # Normalize AI4I column names
    rename_map = {
        "Product ID": "Product_ID",
        "Air temperature [K]": "Air_temperature_K",
        "Process temperature [K]": "Process_temperature_K",
        "Rotational speed [rpm]": "Rotational_speed_rpm",
        "Torque [Nm]": "Torque_Nm",
        "Tool wear [min]": "Tool_wear_min",
        "Machine failure": "Machine_failure"
    }

    data = data.rename(
        columns=rename_map
    )

    return data


# ==========================================================
# LOAD DATASET
# ==========================================================

try:

    df = load_data(
        DATASET_PATH
    )

except FileNotFoundError:

    st.error(
        "CSV file was not found."
    )

    st.code(
        DATASET_PATH
    )

    st.stop()

except Exception as e:

    st.error(
        "Unable to load the AI4I 2020 dataset."
    )

    st.exception(e)

    st.stop()


# ==========================================================
# REQUIRED COLUMNS
# ==========================================================

required_columns = [
    "UDI",
    "Product_ID",
    "Type",
    "Air_temperature_K",
    "Process_temperature_K",
    "Rotational_speed_rpm",
    "Torque_Nm",
    "Tool_wear_min",
    "TWF",
    "HDF",
    "PWF",
    "OSF",
    "RNF",
    "Machine_failure"
]

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

if missing_columns:

    st.error(
        "The dataset is missing required columns."
    )

    st.write(
        "Missing columns:"
    )

    st.write(
        missing_columns
    )

    st.write(
        "Available columns:"
    )

    st.write(
        df.columns.tolist()
    )

    st.stop()


# ==========================================================
# DATA TYPE CLEANING
# ==========================================================

numeric_columns = [
    "UDI",
    "Air_temperature_K",
    "Process_temperature_K",
    "Rotational_speed_rpm",
    "Torque_Nm",
    "Tool_wear_min",
    "TWF",
    "HDF",
    "PWF",
    "OSF",
    "RNF",
    "Machine_failure"
]

for column in numeric_columns:

    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )


# Remove rows where critical machine information is missing
df = df.dropna(
    subset=[
        "Product_ID",
        "Type",
        "Machine_failure"
    ]
).copy()


# ==========================================================
# SESSION STATE
# ==========================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "generated_pm_workorder" not in st.session_state:
    st.session_state.generated_pm_workorder = None


# ==========================================================
# LOGIN / REGISTRATION
# ==========================================================

if not st.session_state.logged_in:

    st.markdown(
        """
        <style>
        .main-title {
            text-align: center;
            font-size: 42px;
            font-weight: bold;
            color: #1f77b4;
        }

        .sub-title {
            text-align: center;
            font-size: 18px;
            color: #666;
            margin-bottom: 30px;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <div class="main-title">
            🏭 Predictive Maintenance System
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <div class="sub-title">
            AI Powered Industrial Maintenance Platform
        </div>
        """,
        unsafe_allow_html=True
    )

    login_tab, register_tab = st.tabs(
        [
            "🔐 Login",
            "📝 Register"
        ]
    )

    # ------------------------------------------------------
    # LOGIN
    # ------------------------------------------------------

    with login_tab:

        st.subheader(
            "Login"
        )

        username = st.text_input(
            "Username",
            key="login_username"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button(
            "Login",
            use_container_width=True,
            key="login_button"
        ):

            if not username.strip() or not password:

                st.warning(
                    "Please enter username and password."
                )

            elif login_user(
                username,
                password
            ):

                st.session_state.logged_in = True
                st.session_state.username = (
                    username.strip()
                )

                st.success(
                    "Login successful!"
                )

                st.rerun()

            else:

                st.error(
                    "Invalid username or password."
                )

    # ------------------------------------------------------
    # REGISTRATION
    # ------------------------------------------------------

    with register_tab:

        st.subheader(
            "Create Account"
        )

        new_username = st.text_input(
            "Choose Username",
            key="register_username"
        )

        new_password = st.text_input(
            "Choose Password",
            type="password",
            key="register_password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password"
        )

        if st.button(
            "Register",
            use_container_width=True,
            key="register_button"
        ):

            if (
                not new_username.strip()
                or not new_password
                or not confirm_password
            ):

                st.warning(
                    "Please fill in all fields."
                )

            elif len(new_password) < 6:

                st.warning(
                    "Password must contain at least 6 characters."
                )

            elif new_password != confirm_password:

                st.error(
                    "Passwords do not match."
                )

            elif register_user(
                new_username,
                new_password
            ):

                st.success(
                    "Registration successful! "
                    "You can now login."
                )

            else:

                st.error(
                    "Username already exists."
                )

    st.stop()


# ==========================================================
# SIDEBAR
# ==========================================================

st.sidebar.title(
    "🏭 Predictive Maintenance"
)

st.sidebar.write(
    f"Logged in as: **{st.session_state.username}**"
)

st.sidebar.markdown("---")


if st.sidebar.button(
    "🚪 Logout",
    use_container_width=True,
    key="logout_button"
):

    st.session_state.logged_in = False
    st.session_state.username = ""

    st.rerun()


st.sidebar.markdown("---")


# ==========================================================
# NAVIGATION
# ==========================================================

page = st.sidebar.radio(
    "Select Module",
    [
        "Dashboard",
        "EDA",
        "Machine Explorer",
        "AI Maintenance Assistant",
        "Work Order Management",
        "Preventive Maintenance"
    ]
)


# ==========================================================
# DASHBOARD
# ==========================================================

if page == "Dashboard":

    st.title(
        "📊 Predictive Maintenance Dashboard"
    )

    st.write(
        "Interactive dashboard for analyzing machine "
        "failures and sensor characteristics."
    )

    st.sidebar.markdown("---")

    st.sidebar.header(
        "🔍 Dashboard Filters"
    )

    machine_type_options = sorted(
        df["Type"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    machine_types = st.sidebar.multiselect(
        "Select Machine Type",
        machine_type_options,
        default=machine_type_options,
        key="dashboard_machine_types"
    )

    failure_filter = st.sidebar.selectbox(
        "Machine Failure",
        [
            "All",
            "No Failure",
            "Failure"
        ],
        key="dashboard_failure"
    )

    filtered_df = df[
        df["Type"].astype(str).isin(
            machine_types
        )
    ].copy()

    if failure_filter == "No Failure":

        filtered_df = filtered_df[
            filtered_df["Machine_failure"] == 0
        ]

    elif failure_filter == "Failure":

        filtered_df = filtered_df[
            filtered_df["Machine_failure"] == 1
        ]

    total_machines = len(
        filtered_df
    )

    failures = (
        int(
            filtered_df["Machine_failure"].sum()
        )
        if total_machines > 0
        else 0
    )

    healthy = (
        total_machines - failures
    )

    avg_rpm = (
        filtered_df["Rotational_speed_rpm"].mean()
        if total_machines > 0
        else 0
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Records",
        f"{total_machines:,}"
    )

    c2.metric(
        "Machine Failures",
        f"{failures:,}"
    )

    c3.metric(
        "No Failure",
        f"{healthy:,}"
    )

    c4.metric(
        "Average RPM",
        f"{avg_rpm:,.2f}"
    )

    st.markdown("---")

    if filtered_df.empty:

        st.warning(
            "No machines match the selected filters."
        )

    else:

        row1_col1, row1_col2 = st.columns(2)

        # --------------------------------------------------
        # Failure distribution
        # --------------------------------------------------

        with row1_col1:

            st.subheader(
                "Machine Failure Distribution"
            )

            fail_counts = (
                filtered_df["Machine_failure"]
                .value_counts()
                .reindex(
                    [0, 1],
                    fill_value=0
                )
                .reset_index()
            )

            fail_counts.columns = [
                "Status",
                "Count"
            ]

            fail_counts["Status"] = (
                fail_counts["Status"]
                .map(
                    {
                        0: "No Failure",
                        1: "Failure"
                    }
                )
            )

            fig_pie = px.pie(
                fail_counts,
                values="Count",
                names="Status",
                hole=0.45,
                color="Status",
                color_discrete_map={
                    "No Failure": "#0083B8",
                    "Failure": "#E74C3C"
                }
            )

            st.plotly_chart(
                fig_pie,
                use_container_width=True
            )

        # --------------------------------------------------
        # Machine type distribution
        # --------------------------------------------------

        with row1_col2:

            st.subheader(
                "Machine Type Distribution"
            )

            type_counts = (
                filtered_df["Type"]
                .value_counts()
                .reset_index()
            )

            type_counts.columns = [
                "Type",
                "Count"
            ]

            fig_bar = px.bar(
                type_counts,
                x="Type",
                y="Count",
                color="Type",
                text="Count"
            )

            fig_bar.update_traces(
                textposition="outside"
            )

            st.plotly_chart(
                fig_bar,
                use_container_width=True
            )

        row2_col1, row2_col2 = st.columns(2)

        # --------------------------------------------------
        # RPM distribution
        # --------------------------------------------------

        with row2_col1:

            st.subheader(
                "Rotational Speed Distribution"
            )

            fig_rpm = px.histogram(
                filtered_df,
                x="Rotational_speed_rpm",
                nbins=50,
                marginal="box",
                color_discrete_sequence=[
                    "#2CA02C"
                ]
            )

            fig_rpm.update_layout(
                xaxis_title="Rotational Speed (RPM)",
                yaxis_title="Number of Records"
            )

            st.plotly_chart(
                fig_rpm,
                use_container_width=True
            )

        # --------------------------------------------------
        # Tool wear
        # --------------------------------------------------

        with row2_col2:

            st.subheader(
                "Tool Wear Distribution"
            )

            fig_tool = px.histogram(
                filtered_df,
                x="Tool_wear_min",
                nbins=50,
                marginal="box",
                color_discrete_sequence=[
                    "#FFA500"
                ]
            )

            fig_tool.update_layout(
                xaxis_title="Tool Wear (minutes)",
                yaxis_title="Number of Records"
            )

            st.plotly_chart(
                fig_tool,
                use_container_width=True
            )

        row3_col1, row3_col2 = st.columns(2)

        # --------------------------------------------------
        # Failures by type
        # --------------------------------------------------

        with row3_col1:

            st.subheader(
                "Failures by Machine Type"
            )

            failure_by_type = (
                filtered_df
                .groupby("Type")["Machine_failure"]
                .sum()
                .reset_index()
            )

            failure_by_type.columns = [
                "Type",
                "Failures"
            ]

            fig_failure_type = px.bar(
                failure_by_type,
                x="Type",
                y="Failures",
                color="Type",
                text="Failures"
            )

            fig_failure_type.update_traces(
                textposition="outside"
            )

            st.plotly_chart(
                fig_failure_type,
                use_container_width=True
            )

        # --------------------------------------------------
        # Tool wear vs failure
        # --------------------------------------------------

        with row3_col2:

            st.subheader(
                "Tool Wear vs Machine Failure"
            )

            plot_df = filtered_df.copy()

            plot_df["Failure Status"] = (
                plot_df["Machine_failure"]
                .map(
                    {
                        0: "No Failure",
                        1: "Failure"
                    }
                )
            )

            fig_tool_failure = px.box(
                plot_df,
                x="Failure Status",
                y="Tool_wear_min",
                color="Failure Status",
                color_discrete_map={
                    "No Failure": "#0083B8",
                    "Failure": "#E74C3C"
                }
            )

            st.plotly_chart(
                fig_tool_failure,
                use_container_width=True
            )


# ==========================================================
# EDA
# ==========================================================

elif page == "EDA":

    st.title(
        "📈 Exploratory Data Analysis"
    )

    st.write(
        "Explore the AI4I 2020 predictive maintenance dataset."
    )

    st.subheader(
        "Dataset Overview"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Rows",
        f"{df.shape[0]:,}"
    )

    c2.metric(
        "Columns",
        df.shape[1]
    )

    c3.metric(
        "Missing Values",
        int(df.isnull().sum().sum())
    )

    c4.metric(
        "Duplicate Rows",
        int(df.duplicated().sum())
    )

    st.markdown("---")

    st.subheader(
        "Dataset Preview"
    )

    st.dataframe(
        df.head(10),
        use_container_width=True
    )

    st.subheader(
        "Column Information"
    )

    info_df = pd.DataFrame(
        {
            "Column": df.columns,
            "Data Type": [
                str(dtype)
                for dtype in df.dtypes
            ],
            "Missing Values": [
                int(
                    df[column].isnull().sum()
                )
                for column in df.columns
            ],
            "Unique Values": [
                int(
                    df[column].nunique()
                )
                for column in df.columns
            ]
        }
    )

    st.dataframe(
        info_df,
        use_container_width=True
    )

    st.markdown("---")

    # ------------------------------------------------------
    # FAILURE MACHINES
    # ------------------------------------------------------

    st.subheader(
        "⚠️ Failure Machines"
    )

    failure_machines = df[
        df["Machine_failure"] == 1
    ].copy()

    if failure_machines.empty:

        st.success(
            "No machine failures detected."
        )

    else:

        failure_columns = [
            "UDI",
            "Product_ID",
            "Type",
            "Air_temperature_K",
            "Process_temperature_K",
            "Rotational_speed_rpm",
            "Torque_Nm",
            "Tool_wear_min",
            "TWF",
            "HDF",
            "PWF",
            "OSF",
            "RNF",
            "Machine_failure"
        ]

        failure_table = (
            failure_machines[
                failure_columns
            ].copy()
        )

        st.write(
            f"Total Failed Records: "
            f"{len(failure_table):,}"
        )

        st.dataframe(
            failure_table,
            use_container_width=True
        )

        csv = failure_table.to_csv(
            index=False
        )

        st.download_button(
            "⬇️ Download Failure Report",
            data=csv,
            file_name="Failure_Machine_Report.csv",
            mime="text/csv",
            key="download_failure_report"
        )

    st.markdown("---")

    # ------------------------------------------------------
    # FAILURE MODE SUMMARY
    # ------------------------------------------------------

    st.subheader(
        "Failure Mode Summary"
    )

    failure_modes = pd.DataFrame(
        {
            "Failure Mode": [
                "Tool Wear Failure",
                "Heat Dissipation Failure",
                "Power Failure",
                "Overstrain Failure",
                "Random Failure"
            ],
            "Count": [
                int(df["TWF"].sum()),
                int(df["HDF"].sum()),
                int(df["PWF"].sum()),
                int(df["OSF"].sum()),
                int(df["RNF"].sum())
            ]
        }
    )

    fig_failure_modes = px.bar(
        failure_modes,
        x="Failure Mode",
        y="Count",
        color="Failure Mode",
        text="Count"
    )

    fig_failure_modes.update_traces(
        textposition="outside"
    )

    st.plotly_chart(
        fig_failure_modes,
        use_container_width=True
    )

    st.markdown("---")

    st.subheader(
        "📊 Statistical Summary"
    )

    st.dataframe(
        df.describe(),
        use_container_width=True
    )

    st.markdown("---")

    st.subheader(
        "🔥 Correlation Heatmap"
    )

    corr = df.corr(
        numeric_only=True
    )

    fig_corr = px.imshow(
        corr,
        text_auto=".2f",
        aspect="auto",
        color_continuous_scale="RdBu_r"
    )

    st.plotly_chart(
        fig_corr,
        use_container_width=True
    )

    st.markdown("---")

    st.subheader(
        "📉 Feature Distribution"
    )

    numeric_cols = (
        df
        .select_dtypes(
            include=["number"]
        )
        .columns
        .tolist()
    )

    selected_col = st.selectbox(
        "Choose a Numeric Column",
        numeric_cols,
        key="eda_feature"
    )

    fig_hist = px.histogram(
        df,
        x=selected_col,
        nbins=30,
        marginal="box",
        color_discrete_sequence=[
            "#3498DB"
        ]
    )

    st.plotly_chart(
        fig_hist,
        use_container_width=True
    )


# ==========================================================
# MACHINE EXPLORER
# ==========================================================

elif page == "Machine Explorer":

    st.title(
        "🔎 Machine Explorer"
    )

    st.write(
        "Search and inspect an individual machine using "
        "its Product ID."
    )

    product_ids = sorted(
        df["Product_ID"]
        .astype(str)
        .unique()
        .tolist()
    )

    selected_product = st.selectbox(
        "Select Product ID",
        product_ids,
        key="explorer_product"
    )

    selected_machine_df = df[
        df["Product_ID"].astype(str)
        == selected_product
    ]

    if selected_machine_df.empty:

        st.error(
            "Selected machine could not be found."
        )

    else:

        machine = selected_machine_df.iloc[0]

        st.markdown("---")

        st.subheader(
            "Machine Information"
        )

        c1, c2 = st.columns(2)

        with c1:

            st.write(
                f"**Product ID:** "
                f"{machine['Product_ID']}"
            )

            st.write(
                f"**Machine Type:** "
                f"{machine['Type']}"
            )

            st.write(
                f"**UDI:** "
                f"{machine['UDI']}"
            )

        with c2:

            if int(machine["Machine_failure"]) == 1:

                st.error(
                    "🔴 Machine Status: FAILURE"
                )

            else:

                st.success(
                    "🟢 Machine Status: HEALTHY"
                )

        st.markdown("---")

        st.subheader(
            "🌡️ Sensor Values"
        )

        k1, k2, k3 = st.columns(3)

        k1.metric(
            "Air Temperature",
            f"{machine['Air_temperature_K']:.2f} K"
        )

        k2.metric(
            "Process Temperature",
            f"{machine['Process_temperature_K']:.2f} K"
        )

        k3.metric(
            "Rotational Speed",
            f"{machine['Rotational_speed_rpm']:.0f} RPM"
        )

        k4, k5 = st.columns(2)

        k4.metric(
            "Torque",
            f"{machine['Torque_Nm']:.2f} Nm"
        )

        k5.metric(
            "Tool Wear",
            f"{machine['Tool_wear_min']:.0f} min"
        )

        st.markdown("---")

        st.subheader(
            "⚠️ Failure Analysis"
        )

        failures = []

        failure_map = {
            "TWF": "Tool Wear Failure (TWF)",
            "HDF": "Heat Dissipation Failure (HDF)",
            "PWF": "Power Failure (PWF)",
            "OSF": "Overstrain Failure (OSF)",
            "RNF": "Random Failure (RNF)"
        }

        for column, description in failure_map.items():

            if int(machine[column]) == 1:
                failures.append(description)

        if not failures:

            st.success(
                "✅ No specific failure mode is recorded."
            )

        else:

            for failure in failures:
                st.warning(failure)

        st.markdown("---")

        st.subheader(
            "❤️ Health Status"
        )

        if int(machine["Machine_failure"]) == 0:

            health = 100

            st.success(
                "Healthy Machine"
            )

        else:

            health = 35

            st.error(
                "Machine Failure Recorded"
            )

        st.progress(
            health / 100
        )

        st.write(
            f"Health Score: {health}%"
        )

        st.caption(
            "This score is a visualization based on the "
            "recorded Machine_failure value. It is not an "
            "ML-generated probability."
        )

        st.markdown("---")

        st.subheader(
            "📊 Sensor Overview"
        )

        sensor_df = pd.DataFrame(
            {
                "Sensor": [
                    "Air Temperature",
                    "Process Temperature",
                    "RPM",
                    "Torque",
                    "Tool Wear"
                ],
                "Value": [
                    machine["Air_temperature_K"],
                    machine["Process_temperature_K"],
                    machine["Rotational_speed_rpm"],
                    machine["Torque_Nm"],
                    machine["Tool_wear_min"]
                ]
            }
        )

        fig_sensor = px.bar(
            sensor_df,
            x="Sensor",
            y="Value",
            color="Sensor",
            text="Value"
        )

        fig_sensor.update_traces(
            texttemplate="%{text:.2f}",
            textposition="outside"
        )

        st.plotly_chart(
            fig_sensor,
            use_container_width=True
        )

        st.subheader(
            "📋 Complete Machine Record"
        )

        st.dataframe(
            machine.to_frame(
                name="Value"
            ),
            use_container_width=True
        )


# ==========================================================
# AI MAINTENANCE ASSISTANT
# ==========================================================

elif page == "AI Maintenance Assistant":

    st.title(
        "🤖 AI Maintenance Assistant"
    )

    st.write(
        "Generate an AI-powered maintenance report using Ollama."
    )

    ollama_ok, ollama_error = check_ollama_model()

    if ollama_ok:

        st.success(
            f"🟢 Ollama connected — Model: {OLLAMA_MODEL}"
        )

    else:

        st.warning(
            "⚠️ Ollama is not ready."
        )

        st.code(
            ollama_error
        )

    product_ids = sorted(
        df["Product_ID"]
        .astype(str)
        .unique()
        .tolist()
    )

    selected_product = st.selectbox(
        "Select Product ID",
        product_ids,
        key="ai_product"
    )

    machine = df[
        df["Product_ID"].astype(str)
        == selected_product
    ].iloc[0]

    st.subheader(
        "Machine Summary"
    )

    c1, c2 = st.columns(2)

    with c1:

        st.metric(
            "Machine Type",
            machine["Type"]
        )

        st.metric(
            "RPM",
            f"{machine['Rotational_speed_rpm']:.0f}"
        )

        st.metric(
            "Torque",
            f"{machine['Torque_Nm']:.2f} Nm"
        )

    with c2:

        st.metric(
            "Air Temp",
            f"{machine['Air_temperature_K']:.2f} K"
        )

        st.metric(
            "Process Temp",
            f"{machine['Process_temperature_K']:.2f} K"
        )

        st.metric(
            "Tool Wear",
            f"{machine['Tool_wear_min']:.0f} min"
        )

    st.subheader(
        "Failure Indicators"
    )

    indicators = [
        ("Machine Failure", "Machine_failure"),
        ("TWF", "TWF"),
        ("HDF", "HDF"),
        ("PWF", "PWF"),
        ("OSF", "OSF"),
        ("RNF", "RNF")
    ]

    indicator_columns = st.columns(6)

    for column, (label, field) in zip(
        indicator_columns,
        indicators
    ):

        column.metric(
            label,
            int(machine[field])
        )

    prompt = f"""
You are an Industrial Predictive Maintenance AI.

Analyze ONLY the machine data supplied below.

Machine data:

Product ID: {machine['Product_ID']}
Machine Type: {machine['Type']}

Air Temperature: {machine['Air_temperature_K']} K
Process Temperature: {machine['Process_temperature_K']} K
Rotational Speed: {machine['Rotational_speed_rpm']} RPM
Torque: {machine['Torque_Nm']} Nm
Tool Wear: {machine['Tool_wear_min']} minutes

Machine Failure: {machine['Machine_failure']}
Tool Wear Failure: {machine['TWF']}
Heat Dissipation Failure: {machine['HDF']}
Power Failure: {machine['PWF']}
Overstrain Failure: {machine['OSF']}
Random Failure: {machine['RNF']}

Generate a professional maintenance report using:

## 1. Machine Health Summary

## 2. Failure Analysis

## 3. Root Cause

## 4. Risk Level

Choose exactly one:
Low / Medium / High

## 5. Maintenance Recommendation

## 6. Preventive Actions

## 7. Final Conclusion

Rules:

- Use only the supplied data.
- Do not invent sensor readings.
- Do not invent failure types.
- Do not claim that an unrecorded failure exists.
- If Machine Failure is 0, explicitly state that no machine failure is recorded.
- Clearly distinguish recorded failure indicators from possible risks.
- Keep the report professional and concise.
"""

    if st.button(
        "🤖 Generate AI Maintenance Report",
        type="primary",
        key="generate_ai_report"
    ):

        if not ollama_ok:

            st.error(
                "Ollama is not ready."
            )

            st.code(
                f"ollama pull {OLLAMA_MODEL}"
            )

        else:

            with st.spinner(
                "Generating maintenance report..."
            ):

                report, error = ask_ollama(
                    prompt
                )

            if error:

                st.error(
                    "Unable to generate the AI report."
                )

                st.code(
                    error
                )

            else:

                st.success(
                    "✅ Report Generated Successfully"
                )

                st.markdown(
                    report
                )


# ==========================================================
# WORK ORDER MANAGEMENT
# ==========================================================

elif page == "Work Order Management":

    st.title(
        "🛠 Maintenance Work Order Management"
    )

    tab1, tab2 = st.tabs(
        [
            "Create Work Order",
            "Manage Work Orders"
        ]
    )

    # ======================================================
    # CREATE WORK ORDER
    # ======================================================

    with tab1:

        st.subheader(
            "Create New Work Order"
        )

        product_ids = sorted(
            df["Product_ID"]
            .astype(str)
            .unique()
            .tolist()
        )

        selected_product = st.selectbox(
            "Select Product",
            product_ids,
            key="create_product"
        )

        machine = df[
            df["Product_ID"].astype(str)
            == selected_product
        ].iloc[0]

        col1, col2 = st.columns(2)

        with col1:

            st.write(
                f"**Machine Type:** {machine['Type']}"
            )

            st.write(
                f"**RPM:** {machine['Rotational_speed_rpm']}"
            )

            st.write(
                f"**Torque:** {machine['Torque_Nm']}"
            )

        with col2:

            st.write(
                f"**Tool Wear:** {machine['Tool_wear_min']}"
            )

            st.write(
                "**Machine Failure:** "
                + (
                    "Yes"
                    if int(machine["Machine_failure"]) == 1
                    else "No"
                )
            )

        default_issue = "Routine Inspection"

        if int(machine["TWF"]) == 1:
            default_issue = "Tool Wear Failure"

        elif int(machine["HDF"]) == 1:
            default_issue = "Heat Dissipation Failure"

        elif int(machine["PWF"]) == 1:
            default_issue = "Power Failure"

        elif int(machine["OSF"]) == 1:
            default_issue = "Overstrain Failure"

        elif int(machine["RNF"]) == 1:
            default_issue = "Random Failure"

        issue = st.text_area(
            "Issue Description",
            value=default_issue,
            key="work_issue"
        )

        priority = st.selectbox(
            "Priority",
            [
                "Low",
                "Medium",
                "High",
                "Critical"
            ],
            key="work_priority"
        )

        assigned = st.text_input(
            "Assign Technician",
            key="work_assigned"
        )

        status = st.selectbox(
            "Status",
            [
                "Open",
                "In Progress",
                "Completed"
            ],
            key="work_status"
        )

        if st.button(
            "Create Work Order",
            type="primary",
            key="create_work_order"
        ):

            conn.execute(
                """
                INSERT INTO work_orders
                (
                    product_id,
                    machine_type,
                    issue,
                    priority,
                    assigned_to,
                    status,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(machine["Product_ID"]),
                    str(machine["Type"]),
                    issue.strip(),
                    priority,
                    assigned.strip(),
                    status,
                    datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                )
            )

            conn.commit()

            st.success(
                "✅ Work Order Created Successfully!"
            )

    # ======================================================
    # MANAGE WORK ORDERS
    # ======================================================

    with tab2:

        st.subheader(
            "Manage Work Orders"
        )

        work_orders = pd.read_sql_query(
            """
            SELECT *
            FROM work_orders
            ORDER BY id DESC
            """,
            conn
        )

        if work_orders.empty:

            st.info(
                "No work orders have been created yet."
            )

        else:

            total_orders = len(
                work_orders
            )

            open_orders = len(
                work_orders[
                    work_orders["status"] == "Open"
                ]
            )

            progress_orders = len(
                work_orders[
                    work_orders["status"] == "In Progress"
                ]
            )

            completed_orders = len(
                work_orders[
                    work_orders["status"] == "Completed"
                ]
            )

            k1, k2, k3, k4 = st.columns(4)

            k1.metric(
                "Total Orders",
                total_orders
            )

            k2.metric(
                "Open",
                open_orders
            )

            k3.metric(
                "In Progress",
                progress_orders
            )

            k4.metric(
                "Completed",
                completed_orders
            )

            st.markdown("---")

            search = st.text_input(
                "Search by Product ID",
                key="work_search"
            )

            filtered_orders = (
                work_orders.copy()
            )

            if search.strip():

                filtered_orders = filtered_orders[
                    filtered_orders["product_id"]
                    .astype(str)
                    .str.contains(
                        search.strip(),
                        case=False,
                        na=False
                    )
                ]

            status_filter = st.selectbox(
                "Filter by Status",
                [
                    "All",
                    "Open",
                    "In Progress",
                    "Completed"
                ],
                key="work_status_filter"
            )

            if status_filter != "All":

                filtered_orders = filtered_orders[
                    filtered_orders["status"]
                    == status_filter
                ]

            st.dataframe(
                filtered_orders,
                use_container_width=True
            )

            st.markdown("---")

            # ------------------------------------------------
            # UPDATE
            # ------------------------------------------------

            st.subheader(
                "Update Work Order Status"
            )

            ids = work_orders["id"].tolist()

            selected_id = st.selectbox(
                "Select Work Order ID",
                ids,
                key="update_work_order_id"
            )

            new_status = st.selectbox(
                "New Status",
                [
                    "Open",
                    "In Progress",
                    "Completed"
                ],
                key="update_work_order_status"
            )

            if st.button(
                "Update Status",
                key="update_work_order_button"
            ):

                conn.execute(
                    """
                    UPDATE work_orders
                    SET status = ?
                    WHERE id = ?
                    """,
                    (
                        new_status,
                        selected_id
                    )
                )

                conn.commit()

                st.success(
                    "✅ Status Updated Successfully"
                )

                st.rerun()

            st.markdown("---")

            # ------------------------------------------------
            # DELETE
            # ------------------------------------------------

            st.subheader(
                "Delete Work Order"
            )

            delete_id = st.selectbox(
                "Select Work Order ID to Delete",
                ids,
                key="delete_work_order_id"
            )

            if st.button(
                "Delete Work Order",
                key="delete_work_order_button"
            ):

                conn.execute(
                    """
                    DELETE FROM work_orders
                    WHERE id = ?
                    """,
                    (delete_id,)
                )

                conn.commit()

                st.success(
                    "🗑️ Work Order Deleted Successfully"
                )

                st.rerun()

            st.markdown("---")

            csv = filtered_orders.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                "⬇️ Download Work Orders",
                data=csv,
                file_name="work_orders.csv",
                mime="text/csv",
                key="download_work_orders"
            )


# ==========================================================
# PREVENTIVE MAINTENANCE
# ==========================================================

elif page == "Preventive Maintenance":

    st.title(
        "🔧 Preventive Maintenance"
    )

    # ======================================================
    # CREATE SCHEDULE
    # ======================================================

    st.header(
        "Create Preventive Maintenance Schedule"
    )

    product_ids = sorted(
        df["Product_ID"]
        .astype(str)
        .unique()
        .tolist()
    )

    with st.form(
        "pm_schedule_form"
    ):

        machine_id = st.selectbox(
            "Machine / Product ID",
            product_ids,
            key="pm_machine"
        )

        maintenance_date = st.date_input(
            "Next Maintenance Date",
            value=date.today(),
            key="pm_date"
        )

        frequency = st.selectbox(
            "Frequency",
            [
                "Weekly",
                "Monthly",
                "Quarterly",
                "Yearly"
            ],
            key="pm_frequency"
        )

        technician = st.text_input(
            "Technician",
            key="pm_technician"
        )

        submit_schedule = st.form_submit_button(
            "Add Schedule"
        )

        if submit_schedule:

            if not technician.strip():

                st.warning(
                    "Please enter a technician name."
                )

            else:

                existing = conn.execute(
                    """
                    SELECT id
                    FROM pm_schedule
                    WHERE machine_id = ?
                    """,
                    (machine_id,)
                ).fetchone()

                if existing:

                    st.warning(
                        "A maintenance schedule already exists "
                        "for this machine."
                    )

                else:

                    conn.execute(
                        """
                        INSERT INTO pm_schedule
                        (
                            machine_id,
                            next_maintenance,
                            frequency,
                            technician,
                            created_at
                        )
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            machine_id,
                            maintenance_date.isoformat(),
                            frequency,
                            technician.strip(),
                            datetime.now().strftime(
                                "%Y-%m-%d %H:%M:%S"
                            )
                        )
                    )

                    conn.commit()

                    st.success(
                        "✅ Maintenance Schedule Added Successfully"
                    )

                    st.rerun()

    # ======================================================
    # LOAD SCHEDULE
    # ======================================================

    schedule = pd.read_sql_query(
        """
        SELECT
            id,
            machine_id AS "Machine ID",
            next_maintenance AS "Next Maintenance",
            frequency AS "Frequency",
            technician AS "Technician"
        FROM pm_schedule
        ORDER BY next_maintenance
        """,
        conn
    )

    if not schedule.empty:

        schedule["Next Maintenance"] = (
            pd.to_datetime(
                schedule["Next Maintenance"],
                errors="coerce"
            ).dt.date
        )

    # ======================================================
    # SCHEDULE TABLE
    # ======================================================

    st.header(
        "📅 Maintenance Schedule"
    )

    if schedule.empty:

        st.info(
            "No maintenance schedules available."
        )

    else:

        st.dataframe(
            schedule,
            use_container_width=True
        )

    # ======================================================
    # DATE CALCULATIONS
    # ======================================================

    today = date.today()

    next15 = (
        today + timedelta(days=15)
    )

    upcoming = pd.DataFrame()
    due_today = pd.DataFrame()
    overdue = pd.DataFrame()

    if not schedule.empty:

        valid_schedule = schedule.dropna(
            subset=[
                "Next Maintenance"
            ]
        )

        upcoming = valid_schedule[
            (
                valid_schedule["Next Maintenance"]
                > today
            )
            &
            (
                valid_schedule["Next Maintenance"]
                <= next15
            )
        ].copy()

        due_today = valid_schedule[
            valid_schedule["Next Maintenance"]
            == today
        ].copy()

        overdue = valid_schedule[
            valid_schedule["Next Maintenance"]
            < today
        ].copy()

    # ======================================================
    # UPCOMING
    # ======================================================

    st.header(
        "📅 Upcoming Maintenance"
    )

    if upcoming.empty:

        st.info(
            "No upcoming maintenance in the next 15 days."
        )

    else:

        st.dataframe(
            upcoming,
            use_container_width=True
        )

    # ======================================================
    # DUE TODAY
    # ======================================================

    st.header(
        "⚠️ Due Today"
    )

    if due_today.empty:

        st.info(
            "No maintenance due today."
        )

    else:

        st.warning(
            f"{len(due_today)} maintenance schedule(s) "
            "are due today."
        )

        st.dataframe(
            due_today,
            use_container_width=True
        )

    # ======================================================
    # OVERDUE
    # ======================================================

    st.header(
        "🚨 Overdue Maintenance"
    )

    if overdue.empty:

        st.success(
            "No overdue maintenance."
        )

    else:

        st.error(
            f"{len(overdue)} maintenance schedule(s) "
            "are overdue."
        )

        st.dataframe(
            overdue,
            use_container_width=True
        )

    # ======================================================
    # MAINTENANCE CHECKLIST
    # ======================================================

    st.header(
        "✅ Maintenance Checklist"
    )

    checklist_items = [
        "Lubrication",
        "Oil Level",
        "Motor Inspection",
        "Bearing Check",
        "Safety Inspection"
    ]

    checklist_status = {}

    for item in checklist_items:

        checklist_status[item] = st.checkbox(
            item,
            key=f"check_{item}"
        )

    # ======================================================
    # AI PREVENTIVE WORK ORDER
    # ======================================================

    st.header(
        "🤖 AI Generated Preventive Work Order"
    )

    if schedule.empty:

        st.info(
            "Create at least one maintenance schedule "
            "before generating an AI work order."
        )

    else:

        available_machines = sorted(
            set(
                upcoming["Machine ID"]
                .astype(str)
                .tolist()
                +
                due_today["Machine ID"]
                .astype(str)
                .tolist()
                +
                overdue["Machine ID"]
                .astype(str)
                .tolist()
            )
        )

        if not available_machines:

            available_machines = sorted(
                schedule["Machine ID"]
                .astype(str)
                .unique()
                .tolist()
            )

        ai_machine = st.selectbox(
            "Machine for AI Work Order",
            available_machines,
            key="pm_ai_machine"
        )

        machine_schedule = schedule[
            schedule["Machine ID"].astype(str)
            == str(ai_machine)
        ]

        machine_record = df[
            df["Product_ID"].astype(str)
            == str(ai_machine)
        ]

        if not machine_record.empty:

            machine_info = (
                machine_record.iloc[0]
            )

            machine_data = {
                "Machine ID": str(
                    ai_machine
                ),
                "Machine Type": str(
                    machine_info["Type"]
                ),
                "RPM": float(
                    machine_info[
                        "Rotational_speed_rpm"
                    ]
                ),
                "Torque": float(
                    machine_info["Torque_Nm"]
                ),
                "Tool Wear": float(
                    machine_info["Tool_wear_min"]
                ),
                "Machine Failure": int(
                    machine_info["Machine_failure"]
                )
            }

        else:

            machine_data = {
                "Machine ID": str(
                    ai_machine
                )
            }

        machine_schedule_text = (
            machine_schedule.to_dict(
                orient="records"
            )
        )

        # --------------------------------------------------
        # CHECK OLLAMA
        # --------------------------------------------------

        ollama_ok, ollama_error = (
            check_ollama_model()
        )

        if not ollama_ok:

            st.warning(
                "Ollama is not ready."
            )

            st.code(
                ollama_error
            )

        # --------------------------------------------------
        # GENERATE
        # --------------------------------------------------

        if st.button(
            "🤖 Generate Preventive Work Order",
            type="primary",
            key="generate_pm_work_order"
        ):

            if not ollama_ok:

                st.error(
                    "Please start Ollama and install "
                    f"the {OLLAMA_MODEL} model."
                )

            else:

                # Generate the unique ID in Python.
                # Do NOT ask the LLM to generate the ID.
                generated_work_order = (
                    "PM-"
                    + datetime.now().strftime(
                        "%Y%m%d%H%M%S"
                    )
                    + "-"
                    + uuid.uuid4().hex[:6].upper()
                )

                wo_prompt = f"""
You are an industrial maintenance planner.

Generate ONE preventive maintenance work order.

Selected machine:
{json.dumps(machine_data, indent=2)}

Maintenance schedule:
{json.dumps(machine_schedule_text, indent=2, default=str)}

Checklist:
{json.dumps(checklist_items)}

Return ONLY valid JSON.

Required structure:

{{
    "Priority": "Low",
    "Status": "Open"
}}

Rules:

- Priority must be exactly one of:
  Low, Medium, High
- Status must be exactly:
  Open
- Do not add any other fields.
- Do not invent sensor values.
- Do not invent machine information.
"""

                with st.spinner(
                    "Generating preventive work order..."
                ):

                    raw_response, error = (
                        ask_ollama(
                            wo_prompt,
                            json_mode=True
                        )
                    )

                if error:

                    st.error(
                        "Unable to generate the preventive "
                        "work order."
                    )

                    st.code(
                        error
                    )

                else:

                    try:

                        cleaned = (
                            raw_response
                            .strip()
                        )

                        # Remove markdown fences if present
                        cleaned = re.sub(
                            r"^```json\s*",
                            "",
                            cleaned,
                            flags=re.IGNORECASE
                        )

                        cleaned = re.sub(
                            r"^```\s*",
                            "",
                            cleaned
                        )

                        cleaned = re.sub(
                            r"\s*```$",
                            "",
                            cleaned
                        )

                        wo_data = json.loads(
                            cleaned
                        )

                        priority_value = (
                            wo_data.get(
                                "Priority",
                                "Medium"
                            )
                        )

                        if priority_value not in [
                            "Low",
                            "Medium",
                            "High"
                        ]:

                            priority_value = "Medium"

                        # We control these values ourselves.
                        final_workorder = {
                            "Work Order":
                                generated_work_order,
                            "Machine ID":
                                str(ai_machine),
                            "Priority":
                                priority_value,
                            "Status":
                                "Open"
                        }

                        # Store it in session state so that
                        # the Save button survives reruns.
                        st.session_state[
                            "generated_pm_workorder"
                        ] = final_workorder

                        st.success(
                            "Preventive Work Order Generated"
                        )

                        st.dataframe(
                            pd.DataFrame(
                                [final_workorder]
                            ),
                            use_container_width=True
                        )

                    except Exception as e:

                        st.error(
                            "The AI returned invalid JSON."
                        )

                        st.code(
                            str(raw_response)
                        )

                        st.exception(e)

        # --------------------------------------------------
        # DISPLAY CURRENT GENERATED WORK ORDER
        # --------------------------------------------------

        generated = st.session_state.get(
            "generated_pm_workorder"
        )

        if generated is not None:

            st.markdown("---")

            st.subheader(
                "Generated Work Order"
            )

            st.dataframe(
                pd.DataFrame(
                    [generated]
                ),
                use_container_width=True
            )

            if st.button(
                "💾 Save Work Order",
                key="save_generated_pm"
            ):

                existing = conn.execute(
                    """
                    SELECT id
                    FROM pm_workorders
                    WHERE work_order = ?
                    """,
                    (
                        generated["Work Order"],
                    )
                ).fetchone()

                if existing:

                    st.warning(
                        "This work order already exists."
                    )

                else:

                    conn.execute(
                        """
                        INSERT INTO pm_workorders
                        (
                            work_order,
                            machine_id,
                            priority,
                            status,
                            created_at
                        )
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            generated["Work Order"],
                            generated["Machine ID"],
                            generated["Priority"],
                            generated["Status"],
                            datetime.now().strftime(
                                "%Y-%m-%d %H:%M:%S"
                            )
                        )
                    )

                    conn.commit()

                    st.session_state[
                        "generated_pm_workorder"
                    ] = None

                    st.success(
                        "✅ Preventive Work Order Saved"
                    )

                    st.rerun()

    # ======================================================
    # PREVENTIVE WORK ORDERS
    # ======================================================

    st.header(
        "🛠 Preventive Work Orders"
    )

    pm_workorders = pd.read_sql_query(
        """
        SELECT
            id AS ID,
            work_order AS "Work Order",
            machine_id AS "Machine ID",
            priority AS "Priority",
            status AS "Status",
            created_at AS "Created At"
        FROM pm_workorders
        ORDER BY id DESC
        """,
        conn
    )

    if pm_workorders.empty:

        st.info(
            "No preventive work orders saved."
        )

    else:

        st.dataframe(
            pm_workorders,
            use_container_width=True
        )

        st.subheader(
            "Update Preventive Work Order Status"
        )

        selected_pm_id = st.selectbox(
            "Select Work Order",
            pm_workorders["ID"].tolist(),
            key="pm_update_id"
        )

        new_pm_status = st.selectbox(
            "New Status",
            [
                "Open",
                "In Progress",
                "Completed"
            ],
            key="pm_new_status"
        )

        if st.button(
            "Update Preventive Work Order",
            key="pm_update_button"
        ):

            conn.execute(
                """
                UPDATE pm_workorders
                SET status = ?
                WHERE id = ?
                """,
                (
                    new_pm_status,
                    selected_pm_id
                )
            )

            conn.commit()

            st.success(
                "✅ Preventive Work Order Updated"
            )

            st.rerun()

    # ======================================================
    # MAINTENANCE HISTORY
    # ======================================================

    st.header(
        "📋 Maintenance History"
    )

    with st.form(
        "maintenance_history_form"
    ):

        history_machine = st.selectbox(
            "Machine ID",
            product_ids,
            key="history_machine"
        )

        history_date = st.date_input(
            "Maintenance Date",
            value=date.today(),
            key="history_date"
        )

        history_technician = st.text_input(
            "Technician",
            key="history_technician"
        )

        remarks = st.text_area(
            "Remarks",
            key="history_remarks"
        )

        save_history = st.form_submit_button(
            "Save Maintenance History"
        )

        if save_history:

            if not history_technician.strip():

                st.warning(
                    "Please enter the technician name."
                )

            else:

                conn.execute(
                    """
                    INSERT INTO maintenance_history
                    (
                        machine_id,
                        maintenance_date,
                        technician,
                        remarks,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        history_machine,
                        history_date.isoformat(),
                        history_technician.strip(),
                        remarks.strip(),
                        datetime.now().strftime(
                            "%Y-%m-%d %H:%M:%S"
                        )
                    )
                )

                conn.commit()

                st.success(
                    "✅ Maintenance History Saved"
                )

                st.rerun()

    history_df = pd.read_sql_query(
        """
        SELECT
            id AS ID,
            machine_id AS "Machine ID",
            maintenance_date AS "Maintenance Date",
            technician AS "Technician",
            remarks AS "Remarks",
            created_at AS "Created At"
        FROM maintenance_history
        ORDER BY id DESC
        """,
        conn
    )

    if history_df.empty:

        st.info(
            "No maintenance history available."
        )

    else:

        st.dataframe(
            history_df,
            use_container_width=True
        )

    # ======================================================
    # PREVENTIVE MAINTENANCE KPIs
    # ======================================================

    st.header(
        "📊 Preventive Maintenance KPIs"
    )

    pm_count = len(
        schedule
    )

    upcoming_count = len(
        upcoming
    )

    overdue_count = len(
        overdue
    )

    workorder_count = len(
        pm_workorders
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Scheduled Machines",
        pm_count
    )

    c2.metric(
        "Upcoming",
        upcoming_count
    )

    c3.metric(
        "Overdue",
        overdue_count
    )

    c4.metric(
        "Work Orders",
        workorder_count
    )

    # ======================================================
    # AI RECOMMENDATION
    # ======================================================

    st.header(
        "🤖 AI Maintenance Recommendation"
    )

    recommendation_context = {
        "scheduled_machines": pm_count,
        "upcoming_count": upcoming_count,
        "overdue_count": overdue_count,
        "workorder_count": workorder_count,
        "upcoming": upcoming.to_dict(
            orient="records"
        ),
        "overdue": overdue.to_dict(
            orient="records"
        )
    }

    recommendation_prompt = f"""
You are an industrial predictive maintenance advisor.

Analyze ONLY the following maintenance information:

{json.dumps(
    recommendation_context,
    indent=2,
    default=str
)}

Provide a concise actionable recommendation.

Requirements:

- Write 3 to 5 sentences.
- Mention overdue maintenance if any exists.
- Prioritize safety-critical maintenance.
- Do not invent machines.
- Do not invent sensor values.
- Do not claim information that is not present.
- Keep the language professional.
"""

    if st.button(
        "🤖 Generate AI Recommendation",
        key="generate_pm_recommendation"
    ):

        ollama_ok, ollama_error = (
            check_ollama_model()
        )

        if not ollama_ok:

            st.error(
                "Ollama is not ready."
            )

            st.code(
                ollama_error
            )

        else:

            with st.spinner(
                "Analyzing maintenance schedule..."
            ):

                recommendation, error = (
                    ask_ollama(
                        recommendation_prompt
                    )
                )

            if error:

                st.error(
                    "Unable to generate AI recommendation."
                )

                st.code(
                    error
                )

            else:

                st.success(
                    "AI Recommendation"
                )

                st.write(
                    recommendation
                )