import pandas as pd
import streamlit as st
import plotly.express as px


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="AI4I2020 EDA & Dashboard",
    page_icon="📊",
    layout="wide"
)


# ==========================================================
# LOAD DATA
# ==========================================================

file_path = r"D:\Infosys\New folder\ai4i2020.csv"

df = pd.read_csv(file_path)


# ==========================================================
# RENAME COLUMNS
# ==========================================================

df = df.rename(columns={
    "Product ID": "Product_ID",
    "Air temperature [K]": "Air_temperature_K",
    "Process temperature [K]": "Process_temperature_K",
    "Rotational speed [rpm]": "Rotational_speed_rpm",
    "Torque [Nm]": "Torque_Nm",
    "Tool wear [min]": "Tool_wear_min",
    "Machine failure": "Machine_failure"
})


# ==========================================================
# CHECK REQUIRED COLUMNS
# ==========================================================

required_columns = [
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
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    st.error(
        "The following required columns are missing from the dataset:"
    )
    st.write(missing_columns)
    st.write("Available columns:")
    st.write(df.columns.tolist())
    st.stop()


# ==========================================================
# NAVIGATION
# ==========================================================

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Go to:",
    ["EDA", "Dashboard"]
)


# ==========================================================
# DASHBOARD
# ==========================================================

if page == "Dashboard":

    st.title("📊 Predictive Maintenance Dashboard")

    st.sidebar.header("Filters")


    # ------------------------------------------------------
    # MACHINE TYPE FILTER
    # ------------------------------------------------------

    machine_types = st.sidebar.multiselect(
        "Select Machine Type",
        options=sorted(
            df["Type"].dropna().unique().tolist()
        ),
        default=sorted(
            df["Type"].dropna().unique().tolist()
        ),
        key="dashboard_machine_types"
    )


    # ------------------------------------------------------
    # FAILURE FILTER
    # ------------------------------------------------------

    failure_filter = st.sidebar.selectbox(
        "Machine Failure",
        [
            "All",
            "No Failure",
            "Failure"
        ],
        key="dashboard_failure"
    )


    # ------------------------------------------------------
    # FILTER DATA
    # ------------------------------------------------------

    filtered_df = df[
        df["Type"].isin(machine_types)
    ].copy()


    if failure_filter == "No Failure":

        filtered_df = filtered_df[
            filtered_df["Machine_failure"] == 0
        ]

    elif failure_filter == "Failure":

        filtered_df = filtered_df[
            filtered_df["Machine_failure"] == 1
        ]


    # ------------------------------------------------------
    # KPI CALCULATIONS
    # ------------------------------------------------------

    total_machines = len(filtered_df)

    failures = int(
        filtered_df["Machine_failure"].sum()
    ) if total_machines > 0 else 0

    healthy = total_machines - failures

    avg_rpm = (
        filtered_df["Rotational_speed_rpm"].mean()
        if total_machines > 0
        else 0
    )


    # ------------------------------------------------------
    # KPI CARDS
    # ------------------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Machines",
        total_machines
    )

    col2.metric(
        "Machine Failures",
        failures
    )

    col3.metric(
        "Healthy Machines",
        healthy
    )

    col4.metric(
        "Average RPM",
        f"{avg_rpm:.2f}"
    )


    st.markdown("---")


    # ------------------------------------------------------
    # EMPTY DATA CHECK
    # ------------------------------------------------------

    if filtered_df.empty:

        st.info(
            "No machines match the selected filters."
        )

    else:

        # ==================================================
        # ROW 1
        # ==================================================

        row1_col1, row1_col2 = st.columns(2)


        # --------------------------------------------------
        # FAILURE DISTRIBUTION
        # --------------------------------------------------

        with row1_col1:

            st.subheader(
                "Machine Failure Distribution"
            )

            fail_counts = (
                filtered_df["Machine_failure"]
                .value_counts()
                .reindex([0, 1], fill_value=0)
                .reset_index()
            )

            fail_counts.columns = [
                "Status",
                "Count"
            ]

            fail_counts["Status"] = (
                fail_counts["Status"]
                .map({
                    0: "No Failure",
                    1: "Failure"
                })
            )

            fig_pie = px.pie(
                fail_counts,
                values="Count",
                names="Status",
                hole=0.4,
                color="Status",
                color_discrete_map={
                    "No Failure": "#0083B8",
                    "Failure": "#E74C3C"
                }
            )

            fig_pie.update_layout(
                legend_title="Status"
            )

            st.plotly_chart(
                fig_pie,
                use_container_width=True
            )


        # --------------------------------------------------
        # MACHINE TYPE DISTRIBUTION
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
                text="Count",
                title="Machines by Type"
            )

            fig_bar.update_traces(
                textposition="outside"
            )

            fig_bar.update_layout(
                xaxis_title="Machine Type",
                yaxis_title="Count"
            )

            st.plotly_chart(
                fig_bar,
                use_container_width=True
            )


        # ==================================================
        # ROW 2
        # ==================================================

        row2_col1, row2_col2 = st.columns(2)


        # --------------------------------------------------
        # RPM DISTRIBUTION
        # --------------------------------------------------

        with row2_col1:

            st.subheader(
                "Distribution of Rotational Speed"
            )

            fig_rpm = px.histogram(
                filtered_df,
                x="Rotational_speed_rpm",
                nbins=50,
                marginal="box",
                color_discrete_sequence=["#2ca02c"]
            )

            fig_rpm.update_layout(
                xaxis_title="Rotational Speed (RPM)",
                yaxis_title="Count"
            )

            st.plotly_chart(
                fig_rpm,
                use_container_width=True
            )


        # --------------------------------------------------
        # TOOL WEAR DISTRIBUTION
        # --------------------------------------------------

        with row2_col2:

            st.subheader(
                "Distribution of Tool Wear"
            )

            fig_tool = px.histogram(
                filtered_df,
                x="Tool_wear_min",
                nbins=50,
                marginal="box",
                color_discrete_sequence=["#FFA500"]
            )

            fig_tool.update_layout(
                xaxis_title="Tool Wear (minutes)",
                yaxis_title="Count"
            )

            st.plotly_chart(
                fig_tool,
                use_container_width=True
            )


# ==========================================================
# EDA
# ==========================================================

elif page == "EDA":

    st.title(
        "📈 Exploratory Data Analysis"
    )


    # ======================================================
    # DATASET OVERVIEW
    # ======================================================

    st.subheader(
        "Dataset Overview"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Rows",
        df.shape[0]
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


    # ------------------------------------------------------
    # SHOW DATA
    # ------------------------------------------------------

    st.dataframe(
        df.head(10),
        use_container_width=True
    )

    st.markdown("---")


    # ======================================================
    # FAILURE MACHINES
    # ======================================================

    st.subheader(
        "Failure Machine IDs"
    )

    failure_machines = df[
        df["Machine_failure"] == 1
    ].copy()


    if not failure_machines.empty:

        failure_columns = [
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

        failure_table = failure_machines[
            failure_columns
        ]


        st.write(
            f"Total Failed Machines: {len(failure_table)}"
        )


        st.dataframe(
            failure_table,
            use_container_width=True
        )


        # --------------------------------------------------
        # DOWNLOAD REPORT
        # --------------------------------------------------

        csv = failure_table.to_csv(
            index=False
        )

        st.download_button(
            label="Download Failure Machine Report",
            data=csv,
            file_name="Failure_Machine_Report.csv",
            mime="text/csv",
            key="download_failure_report"
        )


    else:

        st.success(
            "No machine failures detected."
        )


    st.markdown("---")


    # ======================================================
    # STATISTICAL SUMMARY
    # ======================================================

    st.subheader(
        "Statistical Summary"
    )

    st.dataframe(
        df.describe(),
        use_container_width=True
    )


    # ======================================================
    # CORRELATION HEATMAP
    # ======================================================

    st.subheader(
        "Correlation Heatmap"
    )

    corr = df.corr(
        numeric_only=True
    )

    fig_corr = px.imshow(
        corr,
        text_auto=".2f",
        aspect="auto",
        color_continuous_scale="RdBu_r",
        title="Feature Correlation Matrix"
    )

    st.plotly_chart(
        fig_corr,
        use_container_width=True
    )


    # ======================================================
    # FEATURE DISTRIBUTION
    # ======================================================

    st.subheader(
        "Feature Distribution"
    )

    numeric_cols = df.select_dtypes(
        include=["number"]
    ).columns.tolist()


    selected_col = st.selectbox(
        "Choose a Column",
        numeric_cols,
        key="eda_feature"
    )


    fig_hist = px.histogram(
        df,
        x=selected_col,
        nbins=30,
        marginal="box",
        color_discrete_sequence=["blue"],
        title=f"Distribution of {selected_col}"
    )

    st.plotly_chart(
        fig_hist,
        use_container_width=True
    )