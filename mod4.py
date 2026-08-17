import streamlit as st
import pandas as pd
import ollama
import plotly.express as px


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="AI4I2020 Predictive Maintenance",
    page_icon="📊",
    layout="wide"
)


# ==========================================================
# SETTINGS
# ==========================================================

OLLAMA_HOST = "http://127.0.0.1:11434"
FILE_PATH = r"D:\Infosys\New folder\ai4i2020.csv"

# Change this if you have another Ollama model installed.
OLLAMA_MODEL = "llama3.2"


# ==========================================================
# OLLAMA FUNCTION
# ==========================================================

def ask_ollama(prompt):
    """
    Send a prompt to Ollama and return the generated response.
    """

    try:

        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        report = response["message"]["content"]

        return report, None

    except ollama.ResponseError as e:

        return None, f"Ollama error: {e}"

    except Exception as e:

        return None, str(e)


# ==========================================================
# LOAD DATA
# ==========================================================

try:

    df = pd.read_csv(FILE_PATH)

except FileNotFoundError:

    st.error(
        f"CSV file not found:\n{FILE_PATH}"
    )

    st.stop()

except Exception as e:

    st.error(
        f"Error loading CSV file: {e}"
    )

    st.stop()


# ==========================================================
# CLEAN COLUMN NAMES
# ==========================================================

df.columns = df.columns.str.strip()


# ==========================================================
# RENAME AI4I2020 COLUMNS
# ==========================================================

df = df.rename(
    columns={
        "Product ID": "Product_ID",
        "Air temperature [K]": "Air_temperature_K",
        "Process temperature [K]": "Process_temperature_K",
        "Rotational speed [rpm]": "Rotational_speed_rpm",
        "Torque [Nm]": "Torque_Nm",
        "Tool wear [min]": "Tool_wear_min",
        "Machine failure": "Machine_failure"
    }
)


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
        "Some required columns are missing from the dataset."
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


# ==========================================================
# NAVIGATION
# ==========================================================

st.sidebar.title(
    "📌 Navigation"
)


page = st.sidebar.radio(
    "Go to:",
    [
        "EDA",
        "Dashboard",
        "Machine Explorer",
        "AI Maintenance Assistant"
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


    # ------------------------------------------------------
    # MACHINE TYPE FILTER
    # ------------------------------------------------------

    machine_type_options = sorted(
        df["Type"]
        .dropna()
        .unique()
        .tolist()
    )


    machine_types = st.sidebar.multiselect(
        "Select Machine Type",
        options=machine_type_options,
        default=machine_type_options,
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

    total_machines = len(
        filtered_df
    )


    failures = int(
        filtered_df["Machine_failure"].sum()
    ) if total_machines > 0 else 0


    healthy = (
        total_machines - failures
    )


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
        f"{total_machines:,}"
    )


    col2.metric(
        "Machine Failures",
        f"{failures:,}"
    )


    col3.metric(
        "Healthy Machines",
        f"{healthy:,}"
    )


    col4.metric(
        "Average RPM",
        f"{avg_rpm:,.2f}"
    )


    st.markdown("---")


    # ------------------------------------------------------
    # EMPTY DATA CHECK
    # ------------------------------------------------------

    if filtered_df.empty:

        st.warning(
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


            fig_pie.update_layout(
                legend_title="Machine Status"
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
                yaxis_title="Number of Machines"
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
                yaxis_title="Number of Machines"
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
                yaxis_title="Number of Machines"
            )


            st.plotly_chart(
                fig_tool,
                use_container_width=True
            )


        # ==================================================
        # ROW 3
        # ==================================================

        row3_col1, row3_col2 = st.columns(2)


        # --------------------------------------------------
        # FAILURE BY TYPE
        # --------------------------------------------------

        with row3_col1:

            st.subheader(
                "Failures by Machine Type"
            )


            failure_by_type = (
                filtered_df
                .groupby("Type")[
                    "Machine_failure"
                ]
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
                text="Failures",
                title="Machine Failures by Type"
            )


            fig_failure_type.update_traces(
                textposition="outside"
            )


            st.plotly_chart(
                fig_failure_type,
                use_container_width=True
            )


        # --------------------------------------------------
        # TOOL WEAR VS FAILURE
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
                labels={
                    "Failure Status":
                        "Machine Status",
                    "Tool_wear_min":
                        "Tool Wear (minutes)"
                },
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
        "Explore the AI4I2020 predictive maintenance dataset."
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
        f"{df.shape[0]:,}"
    )


    c2.metric(
        "Columns",
        df.shape[1]
    )


    c3.metric(
        "Missing Values",
        int(
            df.isnull()
            .sum()
            .sum()
        )
    )


    c4.metric(
        "Duplicate Rows",
        int(
            df.duplicated()
            .sum()
        )
    )


    st.markdown("---")


    # ======================================================
    # DATA PREVIEW
    # ======================================================

    st.subheader(
        "Dataset Preview"
    )


    st.dataframe(
        df.head(10),
        use_container_width=True
    )


    # ======================================================
    # COLUMN INFORMATION
    # ======================================================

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
                    df[column]
                    .isnull()
                    .sum()
                )
                for column in df.columns
            ],
            "Unique Values": [
                int(
                    df[column]
                    .nunique()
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


    # ======================================================
    # FAILURE MACHINES
    # ======================================================

    st.subheader(
        "⚠️ Failure Machines"
    )


    failure_machines = df[
        df["Machine_failure"] == 1
    ].copy()


    if not failure_machines.empty:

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
            ]
            .copy()
        )


        st.write(
            f"Total Failed Machines: "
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
            label="⬇️ Download Failure Report",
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
    # FAILURE MODE SUMMARY
    # ======================================================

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
        text="Count",
        title="Failure Mode Counts"
    )


    fig_failure_modes.update_traces(
        textposition="outside"
    )


    st.plotly_chart(
        fig_failure_modes,
        use_container_width=True
    )


    st.markdown("---")


    # ======================================================
    # STATISTICAL SUMMARY
    # ======================================================

    st.subheader(
        "📊 Statistical Summary"
    )


    st.dataframe(
        df.describe(),
        use_container_width=True
    )


    st.markdown("---")


    # ======================================================
    # CORRELATION HEATMAP
    # ======================================================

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
        color_continuous_scale="RdBu_r",
        title="Feature Correlation Matrix"
    )


    st.plotly_chart(
        fig_corr,
        use_container_width=True
    )


    st.markdown("---")


    # ======================================================
    # FEATURE DISTRIBUTION
    # ======================================================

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
        ],
        title=f"Distribution of {selected_col}"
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
        "Search and inspect an individual machine "
        "using its Product ID."
    )


    product_ids = sorted(
        df["Product_ID"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )


    if not product_ids:

        st.warning(
            "No Product IDs are available."
        )

        st.stop()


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

        st.stop()


    machine = (
        selected_machine_df
        .iloc[0]
    )


    st.markdown("---")


    # ======================================================
    # MACHINE INFORMATION
    # ======================================================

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


    # ======================================================
    # SENSOR VALUES
    # ======================================================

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


    # ======================================================
    # FAILURE ANALYSIS
    # ======================================================

    st.subheader(
        "⚠️ Failure Analysis"
    )


    failures = []


    if int(machine["TWF"]) == 1:

        failures.append(
            "Tool Wear Failure (TWF)"
        )


    if int(machine["HDF"]) == 1:

        failures.append(
            "Heat Dissipation Failure (HDF)"
        )


    if int(machine["PWF"]) == 1:

        failures.append(
            "Power Failure (PWF)"
        )


    if int(machine["OSF"]) == 1:

        failures.append(
            "Overstrain Failure (OSF)"
        )


    if int(machine["RNF"]) == 1:

        failures.append(
            "Random Failure (RNF)"
        )


    if not failures:

        st.success(
            "✅ No specific failure mode detected."
        )

    else:

        for failure in failures:

            st.warning(
                failure
            )


    st.markdown("---")


    # ======================================================
    # HEALTH STATUS
    # ======================================================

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
            "Machine Needs Maintenance"
        )


    st.progress(
        health / 100
    )


    st.write(
        f"Health Score: {health}%"
    )


    st.caption(
        "Note: This is a simple rule-based visualization "
        "score, not a machine-learning prediction."
    )


    st.markdown("---")


    # ======================================================
    # SENSOR OVERVIEW
    # ======================================================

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
        text="Value",
        title="Selected Machine Sensor Values"
    )


    fig_sensor.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside"
    )


    st.plotly_chart(
        fig_sensor,
        use_container_width=True
    )


    # ======================================================
    # RAW MACHINE DATA
    # ======================================================

    st.subheader(
        "📋 Complete Machine Record"
    )


    machine_display = (
        machine
        .to_frame(name="Value")
    )


    st.dataframe(
        machine_display,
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

    product_ids = sorted(
        df["Product_ID"]
        .dropna()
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

    # ======================================================
    # BUILD PROMPT
    # ======================================================

    prompt = f"""
You are an Industrial Predictive Maintenance AI.

Analyze the following machine data.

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

Generate a professional maintenance report with these sections:

1. Machine Health Summary
2. Failure Analysis
3. Root Cause
4. Risk Level (Low/Medium/High)
5. Maintenance Recommendation
6. Preventive Actions
7. Final Conclusion

Base the answer ONLY on the provided machine data.
Do not invent sensor readings or failure types.

Keep the report professional and easy to understand.
"""

    if st.button(
        "🤖 Generate AI Maintenance Report",
        type="primary",
        key="generate_ai_report"
    ):

        with st.spinner(
            "Generating maintenance report..."
        ):

            report, error = ask_ollama(
                prompt
            )

        if error:

            st.error(
                "Unable to connect to Ollama."
            )

            st.code(
                error
            )

            st.info(
                "Make sure Ollama is running with "
                "`ollama serve` and that the model "
                f"`{OLLAMA_MODEL}` is installed."
            )

        else:

            st.success(
                "Report Generated Successfully"
            )

            st.markdown(
                report
            )
