import streamlit as st
import pandas as pd
import plotly.express as px
import matplotlib.pyplot as plt
import seaborn as sns
import ollama
from database import *
from datetime import date, timedelta, datetime
st.set_page_config(
    page_title="Agentic Facility Ops AI Platform",
    page_icon="🏭",
    layout="wide"
)
st.title("🏭 Agentic Facility Ops AI Platform")
st.markdown(
    """
    ### Predictive Maintenance Dashboard
    Monitor machine health, analyze failures, and support maintenance decisions.
    """
)
df = pd.read_csv("ai4i2020.csv")
create_table()
page = st.sidebar.radio(
    "Navigation",
    ["EDA Analysis","Dashboard","Machine Explorer","Work Order Creation",
        "Work Order Management","Preventive Maintenance"]
)
if page == "EDA Analysis":
    st.title("Exploratory Data Analysis")

    st.write(
        "Exploratory Data Analysis (EDA) is performed to understand the dataset, "
        "identify patterns, detect anomalies, and summarize the key characteristics "
        "before building the dashboard."
    )

    # ==========================
    # Dataset Preview
    # ==========================
    st.markdown("---")
    st.subheader("1. Dataset Preview")

    st.dataframe(df.head(), width="content")

    # ==========================
    # Dataset Shape
    # ==========================
    st.markdown("---")
    st.subheader("2. Dataset Shape")

    col1, col2 = st.columns(2)

    col1.metric("Rows", df.shape[0])
    col2.metric("Columns", df.shape[1])

    # ==========================
    # Column Names
    # ==========================
    st.markdown("---")
    st.subheader("3. Column Names")

    st.write(list(df.columns))

    # ==========================
    # Missing Values
    # ==========================
    st.markdown("---")
    st.subheader("4. Missing Values")

    missing = pd.DataFrame({
        "Column": df.columns,
        "Missing Values": df.isnull().sum().values
    })

    st.dataframe(missing, width="content" )

    # ==========================
    # Duplicate Records
    # ==========================
    st.markdown("---")
    st.subheader("5. Duplicate Records")

    duplicates = df.duplicated().sum()

    st.metric("Duplicate Records", duplicates)

    # ==========================
    # Data Types
    # ==========================
    st.markdown("---")
    st.subheader("6. Data Types")

    dtype = pd.DataFrame({
        "Column": df.columns,
        "Data Type": df.dtypes.astype(str)
    })

    st.dataframe(dtype, width="content")

    # ==========================
    # Summary Statistics
    # ==========================
    st.markdown("---")
    st.subheader("7. Summary Statistics")

    st.dataframe(df.describe(), width="content")

    # ==========================
    # Correlation Heatmap
    # ==========================
    st.markdown("---")
    st.subheader("8. Correlation Heatmap")

    numeric_df = df.select_dtypes(include="number")

    corr = numeric_df.corr()

    fig, ax = plt.subplots(figsize=(10,8))

    sns.heatmap(
        corr,
        annot=True,
        cmap="coolwarm",
        fmt=".2f",
        ax=ax
    )

    st.pyplot(fig)

    # ==========================
    # Air Temperature Distribution
    # ==========================
    st.markdown("---")
    st.subheader("9. Air Temperature Distribution")

    fig, ax = plt.subplots(figsize=(7,4))

    ax.hist(df["Air temperature [K]"], bins=30)

    ax.set_xlabel("Air Temperature (K)")
    ax.set_ylabel("Frequency")

    st.pyplot(fig)

    # ==========================
    # Tool Wear Box Plot
    # ==========================
    st.markdown("---")
    st.subheader("10. Tool Wear Box Plot")

    fig, ax = plt.subplots(figsize=(6,4))

    sns.boxplot(
        y=df["Tool wear [min]"],
        ax=ax
    )

    st.pyplot(fig)

    # ==========================
    # Machine Failure by Product Type
    # ==========================
    st.markdown("---")
    st.subheader("11. Machine Failure by Product Type")

    fig, ax = plt.subplots(figsize=(7,5))

    pd.crosstab(
        df["Type"],
        df["Machine failure"]
    ).plot(
        kind="bar",
        ax=ax
    )

    ax.set_xlabel("Product Type")
    ax.set_ylabel("Count")

    st.pyplot(fig)

    # ==========================
    # Tool Wear vs Machine Failure
    # ==========================
    st.markdown("---")
    st.subheader("12. Tool Wear vs Machine Failure")

    fig, ax = plt.subplots(figsize=(7,5))

    sns.boxplot(
        x="Machine failure",
        y="Tool wear [min]",
        data=df,
        ax=ax
    )

    st.pyplot(fig)

    # ==========================
    # Torque vs Machine Failure
    # ==========================
    st.markdown("---")
    st.subheader("13. Torque vs Machine Failure")

    fig, ax = plt.subplots(figsize=(7,5))

    sns.boxplot(
        x="Machine failure",
        y="Torque [Nm]",
        data=df,
        ax=ax
    )

    st.pyplot(fig)

    # ==========================
    # Air Temperature vs Machine Failure
    # ==========================
    st.markdown("---")
    st.subheader("14. Air Temperature vs Machine Failure")

    fig, ax = plt.subplots(figsize=(7,5))

    sns.boxplot(
        x="Machine failure",
        y="Air temperature [K]",
        data=df,
        ax=ax
    )

    st.pyplot(fig)

    # ==========================
    # Tool Wear vs Torque
    # ==========================
    st.markdown("---")
    st.subheader("15. Tool Wear vs Torque")

    fig, ax = plt.subplots(figsize=(7,5))

    ax.scatter(
        df["Tool wear [min]"],
        df["Torque [Nm]"]
    )

    ax.set_xlabel("Tool Wear (min)")
    ax.set_ylabel("Torque (Nm)")

    st.pyplot(fig)

    # ==========================
    # Skewness
    # ==========================
    st.markdown("---")
    st.subheader("16. Skewness of Numerical Features")

    skew = df.skew(numeric_only=True).reset_index()

    skew.columns = ["Feature", "Skewness"]

    st.dataframe(skew, width="content")

    # ==========================
    # Machine Failure Count
    # ==========================
    st.markdown("---")
    st.subheader("17. Machine Failure Count")

    st.bar_chart(df["Machine failure"].value_counts())

    # ==========================
    # EDA Conclusion
    # ==========================
    st.markdown("---")
    st.subheader("18. EDA Conclusion")

    st.success("""
    • No significant missing values were found in the dataset.

    • Duplicate records are minimal or absent.

    • Machine failures represent a smaller portion of the dataset.

    • Product Type L has the highest number of machines.

    • Air Temperature and Process Temperature show positive correlation.

    • Higher Tool Wear generally corresponds to increased machine failure probability.

    • The dataset is clean and suitable for predictive maintenance analysis and dashboard development.
    """)
elif page == "Dashboard":
    st.sidebar.header("Dashboard Filters")
    product_type = st.sidebar.multiselect(
      "Select Product Type",
       options=df["Type"].unique(),
       default=df["Type"].unique()
    )
    failure_status = st.sidebar.multiselect(
     "Machine Failure",
     options=df["Machine failure"].unique(),
     default=df["Machine failure"].unique()
    )
    filtered_df = df[
     (df["Type"].isin(product_type)) &
     (df["Machine failure"].isin(failure_status))
    ]
    col1, col2, col3, col4 = st.columns(4)
    total_machines = filtered_df.shape[0]

    col1.metric(
      "Total Machines",
       total_machines
    )
    machine_failures = filtered_df["Machine failure"].sum()

    col2.metric(
     "Machine Failures",
      machine_failures
    )
    failure_rate = (
     machine_failures / total_machines
    ) * 100

    col3.metric(
    "Failure Rate",
     f"{failure_rate:.2f}%"
    )
    avg_tool_wear = filtered_df["Tool wear [min]"].mean()

    col4.metric(
      "Average Tool Wear",
      f"{avg_tool_wear:.1f} min"
    )
    col5, col6, col7 = st.columns(3)
    avg_air = filtered_df["Air temperature [K]"].mean()

    col5.metric(
    "Average Air Temperature",
    f"{avg_air:.2f} K"
    )
    avg_process = filtered_df["Process temperature [K]"].mean()

    col6.metric(
     "Average Process Temperature",
      f"{avg_process:.2f} K"
    )
    st.markdown("---")
    st.subheader("Machine Performance Analysis")

    col1, col2 = st.columns(2)
    with col1:

     st.markdown("### Machine Failure Distribution")

     failure_count = (
        filtered_df["Machine failure"]
        .value_counts()
        .reset_index()
      )

     failure_count.columns = ["Machine Failure", "Count"]

     failure_count["Machine Failure"] = failure_count[
        "Machine Failure"
     ].replace({
        0: "No Failure",
        1: "Failure"
     })

    fig1 = px.bar(
        failure_count,
        x="Machine Failure",
        y="Count",
        color="Machine Failure",
        text="Count",
        title="Machine Failure Distribution"
    )

    fig1.update_layout(
        xaxis_title="Machine Status",
        yaxis_title="Number of Machines"
    )

    st.plotly_chart(fig1, width="content")
    with col2:

      st.markdown("### Machine Type Distribution")

      type_count = (
         filtered_df["Type"]
         .value_counts()
         .reset_index()
    )

    type_count.columns = ["Machine Type", "Count"]

    fig2 = px.pie(
        type_count,
        names="Machine Type",
        values="Count",
        hole=0.4,
        title="Machine Type Distribution"
    )

    fig2.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    st.plotly_chart(fig2, width="content")
# ----------------------------------------------------
# RPM Analysis and Tool Wear Analysis
# ----------------------------------------------------

    st.markdown("---")
    st.subheader("Machine Performance Analysis")

    col3, col4 = st.columns(2)

# ================================
# RPM Distribution
# ================================

    with col3:

     st.markdown("### Rotational Speed (RPM) Distribution")

     fig3 = px.histogram(
        filtered_df,
        x="Rotational speed [rpm]",
        nbins=30,
        title="RPM Distribution",
        color_discrete_sequence=["royalblue"]
     )

     fig3.update_layout(
        xaxis_title="Rotational Speed (RPM)",
        yaxis_title="Number of Machines",
        template="plotly_white"
     )

     st.plotly_chart(fig3, width="content")

# ================================
# Tool Wear Distribution
# ================================

    with col4:

      st.markdown("### Tool Wear Distribution")

      fig4 = px.histogram(
        filtered_df,
        x="Tool wear [min]",
        nbins=30,
        title="Tool Wear Distribution",
        color_discrete_sequence=["darkorange"]
     )

      fig4.update_layout(
        xaxis_title="Tool Wear (Minutes)",
        yaxis_title="Number of Machines",
        template="plotly_white"
     )

      st.plotly_chart(fig4, width="content")
      st.markdown("---")
      st.subheader("Tool Wear vs Machine Failure")

      fig5 = px.box(
        filtered_df,
        x="Machine failure",
        y="Tool wear [min]",
        color="Machine failure",
        title="Tool Wear Comparison",
        labels={
        "Machine failure": "Machine Failure",
        "Tool wear [min]": "Tool Wear (Minutes)"
     }
 )

    fig5.update_layout(template="plotly_white")

    st.plotly_chart(fig5, width="content")
    st.markdown("---")
    st.subheader("RPM vs Torque Analysis")

    fig6 = px.scatter(
      filtered_df,
      x="Rotational speed [rpm]",
      y="Torque [Nm]",
      color="Machine failure",
      hover_data=["Type"],
      title="RPM vs Torque"
    )

    fig6.update_layout(
    template="plotly_white"
    )

    st.plotly_chart(fig6, width="content")
    st.markdown("---")
    st.subheader("Failure Type Analysis")

    failure_types = ["TWF", "HDF", "PWF", "OSF", "RNF"]

    failure_summary = filtered_df[failure_types].sum().reset_index()
    failure_summary.columns = ["Failure Type", "Count"]

    fig7 = px.bar(
      failure_summary,
      x="Failure Type",
      y="Count",
      color="Failure Type",
      text="Count",
      title="Failure Type Distribution"
    )

    fig7.update_layout(
      template="plotly_white",
      xaxis_title="Failure Type",
      yaxis_title="Number of Failures"
    )

    st.plotly_chart(fig7, width="content")
    st.markdown("---")
    st.subheader("Machine Data")

    st.dataframe(
      filtered_df,
      width="content",
      height=450
    )
    csv = filtered_df.to_csv(index=False).encode("utf-8")

    st.download_button(
      label="Download Filtered Data",
      data=csv,
      file_name="filtered_machine_data.csv",
      mime="text/csv"
    )
    st.markdown("---")
    st.subheader("Dashboard Summary")

    st.success(f"Total Machines: {total_machines}")

    st.info(f"Machine Failures: {machine_failures}")

    st.warning(f"Failure Rate: {failure_rate:.2f}%")

elif page == "Machine Explorer":

    st.title("🔍 Machine Explorer")

    search_list = [
        f"{row['Product ID']} | Machine ID: {row['UDI']}"
        for _, row in df.iterrows()
    ]

    selected = st.selectbox(
        "Select Product ID",
        options=search_list,
        index=None,
        placeholder="Choose a Machine..."
    )

    if selected:
        product_id = selected.split(" | ")[0]
        machine = df[df["Product ID"] == product_id]
        if product_id:

            machine = df[
            df["Product ID"] == product_id
            ]

            if machine.empty:

                st.error("Product ID not found.")

            else:

                st.success("Machine Found")
                info = machine.iloc[0]

                st.subheader("Machine Information")

                col1, col2 = st.columns(2)

                with col1:

                    st.write("**Product ID:**", info["Product ID"])

                    st.write("**UDI:**", info["UDI"])

                    st.write("**Machine Type:**", info["Type"])

                    st.write("**Air Temperature:**", info["Air temperature [K]"])

                with col2:

                    st.write("**Process Temperature:**", info["Process temperature [K]"])

                    st.write("**RPM:**", info["Rotational speed [rpm]"])

                    st.write("**Torque:**", info["Torque [Nm]"])

                    st.write("**Tool Wear:**", info["Tool wear [min]"])
                st.markdown("---")
                st.subheader("Live Sensor Values")

                col1, col2 = st.columns(2)

                with col1:
                    st.write("**Machine Status:**",
                            "❌ Failed" if info["Machine failure"] == 1 else "✅ Healthy")

                    st.write("**RPM:**", info["Rotational speed [rpm]"])

                    st.write("**Torque:**", f"{info['Torque [Nm]']} Nm")

                with col2:
                    st.write("**Tool Wear:**", f"{info['Tool wear [min]']} min")

                    st.write("**Air Temperature:**", f"{info['Air temperature [K]']} K")
                st.markdown("---")
                st.subheader("Failure Analysis")

                col1, col2 = st.columns(2)

                with col1:
                    st.write("**Machine Failure:**",
                            "1" if info["Machine failure"] == 1 else "0")

                    st.write("**Tool Wear Failure (TWF):**",
                            "1" if info["TWF"] == 1 else "0")

                    st.write("**Heat Dissipation Failure (HDF):**",
                            "1" if info["HDF"] == 1 else "0")

                with col2:
                    st.write("**Power Failure (PWF):**",
                            "1" if info["PWF"] == 1 else "1")

                    st.write("**Overstrain Failure (OSF):**",
                            "1" if info["OSF"] == 1 else "0")

                    st.write("**Random Failure (RNF):**",
                            "1" if info["RNF"] == 1 else "0")
                st.markdown("---")
                st.subheader("Health Status")

                # Determine health status
                if info["Machine failure"] == 1:
                    status = "Critical"
                    recommendation = "Immediate inspection required."

                elif info["Tool wear [min]"] >= 180:
                    status = "Needs Maintenance"
                    recommendation = "Schedule maintenance soon."

                else:
                    status = "Healthy"
                    recommendation = "Machine is operating normally."

                col1, col2 = st.columns(2)

                with col1:
                    st.write("### Current Status")
                    st.success(status)

                with col2:
                    st.write("### Recommendation")
                    st.info(recommendation)
    st.markdown("---")

    st.subheader("🤖 AI Maintenance Analysis")

    if st.button("Analyze Machine Data", width="stretch"):

            with st.spinner("AI is analyzing the selected machine..."):

                    prompt = f"""
            You are an expert Predictive Maintenance Engineer.

            Analyze the following machine sensor data and generate a professional maintenance report.

            Machine Data

            Product ID: {info["Product ID"]}
            Machine Type: {info["Type"]}
            Air Temperature: {info["Air temperature [K]"]} K
            Process Temperature: {info["Process temperature [K]"]} K
            Rotational Speed: {info["Rotational speed [rpm]"]} rpm
            Torque: {info["Torque [Nm]"]} Nm
            Tool Wear: {info["Tool wear [min]"]} min

            Failure Details
            Machine Failure: {"Yes" if info["Machine failure"]==1 else "No"}
            Tool Wear Failure: {"Yes" if info["TWF"]==1 else "No"}
            Heat Dissipation Failure: {"Yes" if info["HDF"]==1 else "No"}
            Power Failure: {"Yes" if info["PWF"]==1 else "No"}
            Overstrain Failure: {"Yes" if info["OSF"]==1 else "No"}
            Random Failure: {"Yes" if info["RNF"]==1 else "No"}

            Generate the report in the following format only.

            ## Overall Machine Health

            ## Current Machine Condition

            ## Root Cause Analysis

            ## Severity Level

            ## Maintenance Recommendation

            ## Preventive Maintenance Tips

            ## Maintenance Priority

            ## Estimated Downtime

            ## Final Conclusion
            """

                    response = ollama.chat(
                        model="qwen2.5:1.5b",
                        messages=[
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ]
                    )

            st.success("Analysis Completed Successfully")

            st.markdown("## 🤖 AI Generated Maintenance Report")

            st.markdown(response["message"]["content"])

elif page == "Work Order Creation":

    st.title("Work Order Creation")

    product_list = sorted(df["Product ID"].unique())

    selected_product = st.selectbox(

        "Select Product ID",

        product_list

    )
    machine = df[df["Product ID"] == selected_product]

    info = machine.iloc[0]
    st.subheader("Machine Information")

    col1, col2 = st.columns(2)

    with col1:

        st.write("**Product ID:**", info["Product ID"])

        st.write("**Machine Type:**", info["Type"])

        st.write("**Air Temperature:**", info["Air temperature [K]"])

        st.write("**Process Temperature:**", info["Process temperature [K]"])

    with col2:

        st.write("**RPM:**", info["Rotational speed [rpm]"])

        st.write("**Torque:**", info["Torque [Nm]"])

        st.write("**Tool Wear:**", info["Tool wear [min]"])

        st.write(
            "**Machine Failure:**",
            "Yes" if info["Machine failure"] == 1 else "No"
        )
    st.markdown("---")

    st.subheader("🛠 Work Order Details")

    # Priority
    if info["Machine failure"] == 1:
        default_priority = "High"
    elif info["Tool wear [min]"] >= 180:
        default_priority = "Medium"
    else:
        default_priority = "Low"

    priority = st.selectbox(
        "Priority",
        ["High", "Medium", "Low"],
        index=["High", "Medium", "Low"].index(default_priority)
    )

    maintenance_type = st.selectbox(
        "Maintenance Type",
        [
            "Corrective Maintenance",
            "Preventive Maintenance",
            "Predictive Maintenance"
        ]
    )

    engineer = st.text_input(
        "Engineer Name",
        placeholder="Enter engineer name"
        )

    status = st.selectbox(
        "Status",
        [
            "Pending",
            "In Progress",
            "Completed"
        ]
    )

    st.markdown("---")

    if st.button("📝 Create Work Order", width="stretch"):

        # Validate inputs
        if engineer.strip() == "":
            st.error("Please enter the Engineer Name.")

        else:

            work_order_id = insert_work_order(

                product_id=info["Product ID"],

                machine_type=info["Type"],

                air_temperature=float(info["Air temperature [K]"]),

                process_temperature=float(info["Process temperature [K]"]),

                rpm=int(info["Rotational speed [rpm]"]),

                torque=float(info["Torque [Nm]"]),

                tool_wear=int(info["Tool wear [min]"]),

                machine_failure="Yes" if info["Machine failure"] == 1 else "No",

                priority=priority,

                maintenance_type=maintenance_type,

                engineer=engineer,

            )

            st.success("✅ Work Order Created Successfully!")

            st.info(f"Work Order ID : WO-{work_order_id}")

            st.markdown("### 📋 Created Work Order")

            st.write("**Work Order ID:**", f"WO-{work_order_id}")

            st.write("**Product ID:**", info["Product ID"])

            st.write("**Machine Type:**", info["Type"])

            st.write("**Priority:**", priority)

            st.write("**Maintenance Type:**", maintenance_type)

            st.write("**Engineer:**", engineer)

            st.write("**Status:**", "Pending")

elif page == "Work Order Management":

    st.title("Work Order Management")
    st.subheader("📄 All Work Orders")

    records = get_all_work_orders()
    
    if len(records) == 0:

        st.warning("No Work Orders Found.")

    else:

        columns = [

            "Work Order ID",

            "Product ID",

            "Machine Type",

            "Air Temperature",

            "Process Temperature",

            "RPM",

            "Torque",

            "Tool Wear",

            "Machine Failure",

            "Priority",

            "Maintenance Type",

            "Engineer",

            "Status",

            "Created Date"

        ]

        work_df = pd.DataFrame(records, columns=columns)
        
        total_orders = len(work_df)

        pending_orders = len(work_df[work_df["Status"] == "Pending"])

        in_progress_orders = len(work_df[work_df["Status"] == "In Progress"])

        completed_orders = len(work_df[work_df["Status"] == "Completed"])
        st.subheader("🔍 Search Work Orders")

        search_work_order = st.text_input("Search by Work Order ID")

        search_product = st.text_input("Search by Product ID")

        if search_work_order:
            work_df = work_df[
                work_df["Work Order ID"].astype(str) == search_work_order.strip()
            ]

        if search_product:
            work_df = work_df[
                work_df["Product ID"].astype(str).str.contains(
                    search_product.strip(),
                    case=False,
                    na=False
                )
            ]
        st.subheader("Filter Work Orders")

        status_filter = st.selectbox(
            "Filter by Status",
            [
                "All",
                "Pending",
                "In Progress",
                "Completed"
            ]
        )
        if status_filter != "All":
            work_df = work_df[
                work_df["Status"] == status_filter
            ]

        st.subheader("Work Order Summary")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                label="Total Work Orders",
                value=total_orders
            )

        with col2:
            st.metric(
                label="Pending",
                value=pending_orders
            )

        with col3:
            st.metric(
                label="In Progress",
                value=in_progress_orders
            )

        with col4:
            st.metric(
                label="Completed",
                value=completed_orders
            )

        st.markdown("---")
        st.subheader("📄 All Work Orders")

        st.dataframe(
            work_df,
            width="stretch",
            hide_index=True
        )
        st.markdown("---")

        st.subheader("Update Work Order Status")

        selected_work_order = st.selectbox(

            "Select Work Order ID",

            work_df["Work Order ID"]

        )
        new_status = st.selectbox(

        "Select New Status",

        [

            "Pending",

            "In Progress",

            "Completed"

        ]

        )
        if st.button("Update Status", width="stretch"):

            update_work_order_status(

                selected_work_order,

                new_status

            )

            st.success("✅ Work Order Status Updated Successfully!")

            st.rerun()
        st.markdown("---")

        st.subheader("Delete Work Order")

        delete_work_order_id = st.selectbox(
            "Select Work Order ID to Delete",
            work_df["Work Order ID"],
            key="delete_work_order"
        )
        if st.button("Delete Work Order", width="stretch"):

            delete_work_order(delete_work_order_id)

            st.success("✅ Work Order Deleted Successfully!")

            st.rerun()
        st.markdown("---")

        st.subheader("Download Work Orders")

        csv = work_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label=" Download Work Orders (CSV)",
            data=csv,
            file_name="work_orders.csv",
            mime="text/csv",
            width="stretch"
        )
elif page == "Preventive Maintenance":

    st.title("🛠 Preventive Maintenance")

    st.markdown("Schedule preventive maintenance for machines.")
    machine_ids = sorted(df["Product ID"].unique())

    selected_product = st.selectbox(
        "Select Product ID",
        machine_ids
    )

    machine = df[df["Product ID"] == selected_product].iloc[0]
    
    st.markdown("---")

    with st.container(border=True):

        st.subheader("Machine Information")

        col1, col2 = st.columns(2)

        with col1:

            st.metric(
                "Product ID",
                machine["Product ID"]
            )

            st.metric(
                "Machine Type",
                machine["Type"]
            )

        with col2:

            st.metric(
                "Air Temperature",
                f"{machine['Air temperature [K]']:.1f} K"
            )

            st.metric(
                "Rotational Speed",
                f"{int(machine['Rotational speed [rpm]'])} RPM"
            )


    st.markdown("---")

    st.subheader("Maintenance Details")

    maintenance_type = st.selectbox(
            "Maintenance Type",
                [
                    "Preventive",
                    "Inspection",
                    "Calibration",
                    "Lubrication"
                ]
            )

    frequency = st.selectbox(
            "Maintenance Frequency",
                [
                    "Daily",
                    "Weekly",
                    "Monthly",
                    "Quarterly",
                    "Half-Yearly",
                    "Yearly"
                ]
            )

    technician = st.text_input(
                "Technician Name"
            )

    scheduled_date = st.date_input(
                "Scheduled Date",
                value=date.today()
            )
    checklist = st.multiselect(

            "Maintenance Checklist",

            [

                "Lubrication",

                "Bearing Inspection",

                "Bolt Tightening",

                "Cleaning",

                "Sensor Inspection",

                "Temperature Check"

            ]

        )
    status = "Scheduled"

    status = st.selectbox(
    "Status",
    ["Scheduled"],
    disabled=False
    )
    if frequency == "Daily":
        next_due_date = scheduled_date + timedelta(days=1)

    elif frequency == "Weekly":
        next_due_date = scheduled_date + timedelta(days=7)

    elif frequency == "Monthly":
        next_due_date = scheduled_date + timedelta(days=30)

    elif frequency == "Quarterly":
        next_due_date = scheduled_date + timedelta(days=90)

    elif frequency == "Half-Yearly":
        next_due_date = scheduled_date + timedelta(days=180)

    else:
        next_due_date = scheduled_date + timedelta(days=365)
    st.date_input(
    "Next Maintenance Date",
    value=next_due_date
    )
    st.markdown("---")

    if st.button("Save Preventive Schedule", width="stretch"):

        if technician.strip() == "":

            st.warning("Please enter technician name.")

        elif len(checklist) == 0:

            st.warning("Please select at least one checklist item.")

        else:

            schedule_id = insert_preventive_schedule(

                product_id=machine["Product ID"],

                machine_type=machine["Type"],

                maintenance_type=maintenance_type,

                frequency=frequency,

                technician=technician,

                scheduled_date=str(scheduled_date),

                next_due_date=str(next_due_date),

                checklist=", ".join(checklist),

                status=status

            )

            st.success("✅ Preventive Maintenance Schedule Created Successfully!")

            st.info(f"Schedule ID : PM-{schedule_id}")
    st.markdown("---")

    st.header("📋 Preventive Maintenance Schedules")
    records = get_all_preventive_schedules()

    columns = [

            "Schedule ID",

            "Product ID",

            "Machine Type",

            "Maintenance Type",

            "Frequency",

            "Technician",

            "Scheduled Date",

            "Next Due Date",

            "Checklist",

            "Status",

            "Created Date"

        ]
    
    preventive_df = pd.DataFrame(records, columns=columns)
    st.subheader("🔍 Search")

    search = st.text_input(
        "Search by Schedule ID or Product ID"
    )

    if search:

        preventive_df = preventive_df[
            (preventive_df["Schedule ID"].astype(str) == search)
            |
            (preventive_df["Product ID"].astype(str).str.contains(search, case=False, na=False))
        ]
    status_filter = st.selectbox(

    "Filter by Status",

    [

        "All",

        "Scheduled",

        "In Progress",

        "Completed",

        "Overdue"

    ]

    )

    if status_filter != "All":

        preventive_df = preventive_df[
            preventive_df["Status"] == status_filter
        ]
    total = len(preventive_df)

    scheduled = len(
        preventive_df[preventive_df["Status"] == "Scheduled"]
    )

    progress = len(
        preventive_df[preventive_df["Status"] == "In Progress"]
    )

    completed = len(
        preventive_df[preventive_df["Status"] == "Completed"]
    )

    overdue = len(
        preventive_df[preventive_df["Status"] == "Overdue"]
    )

    st.subheader("📊 Maintenance Summary")

    col1,col2,col3,col4,col5 = st.columns(5)

    col1.metric("Total", total)

    col2.metric("Scheduled", scheduled)

    col3.metric("In Progress", progress)

    col4.metric("Completed", completed)

    col5.metric("Overdue", overdue)
    st.subheader("📄 Preventive Maintenance Records")

    st.dataframe(
        preventive_df,
        width="stretch",
        hide_index=True
    )
    st.markdown("---")

    st.subheader("Update Maintenance Status")

    schedule_id = st.number_input(
        "Enter Schedule ID",
        min_value=1,
        step=1
    )

    new_status = st.selectbox(
        "Select New Status",
        [
            "Scheduled",
            "In Progress",
            "Completed",
            "Overdue"
        ]
    )

    if st.button("Update Status"):

        update_preventive_status(schedule_id, new_status)

        st.success("✅ Status Updated Successfully!")

        st.rerun()
    st.markdown("---")

    st.subheader("Delete Schedule")

    delete_id = st.number_input(
        "Enter Schedule ID to Delete",
        min_value=1,
        step=1,
        key="delete_schedule"
    )

    if st.button("Delete Schedule"):

        delete_preventive_schedule(delete_id)

        st.success("✅ Schedule Deleted Successfully!")

        st.rerun()
    st.markdown("---")
    st.subheader("Download Preventive Maintenance Report")

    csv = preventive_df.to_csv(index=False).encode("utf-8")

    st.download_button(

        label="Download CSV",

        data=csv,

        file_name="Preventive_Maintenance_Report.csv",

        mime="text/csv"

    )
    st.markdown("---")
    st.header("📅 Maintenance Calendar")
    calendar_df = preventive_df[[
    "Schedule ID",
    "Product ID",
    "Machine Type",
    "Technician",
    "Scheduled Date",
    "Next Due Date",
    "Status"
    ]]

    st.dataframe(
        calendar_df,
        width="stretch",
        hide_index=True
    )
    st.markdown("---")
    st.subheader("Upcoming Maintenance (Next 7 Days)")

    today = date.today()
    next_week = today + timedelta(days=7)

    upcoming_df = preventive_df.copy()

    upcoming_df["Next Due Date"] = pd.to_datetime(
        upcoming_df["Next Due Date"]
    ).dt.date

    upcoming_df = upcoming_df[
        (upcoming_df["Next Due Date"] >= today)
        &
        (upcoming_df["Next Due Date"] <= next_week)
    ]

    if upcoming_df.empty:

        st.success("No maintenance scheduled in the next 7 days.")

    else:

        st.dataframe(
            upcoming_df,
            width="stretch",
            hide_index=True
        )
    st.markdown("---")
    st.header("Maintenance History")
    history_df = preventive_df[
    preventive_df["Status"] == "Completed"
    ]
    if history_df.empty:

        st.info("No completed maintenance history available.")

    else:

        st.dataframe(

                history_df,

                width="stretch",

                hide_index=True

            )
    st.markdown("---")
    st.header("Generate Preventive Work Order")
    schedule_ids = preventive_df["Schedule ID"].tolist()

    if len(schedule_ids) == 0:

        st.info("No schedules available.")

    else:

        selected_schedule = st.selectbox(

            "Select Schedule ID",

            schedule_ids

        )
    selected = preventive_df[
    preventive_df["Schedule ID"] == selected_schedule
    ].iloc[0]
    st.write("### Schedule Details")

    col1, col2 = st.columns(2)

    with col1:

        st.write("**Product ID:**", selected["Product ID"])
        st.write("**Machine Type:**", selected["Machine Type"])
        st.write("**Maintenance Type:**", selected["Maintenance Type"])

    with col2:

        st.write("**Technician:**", selected["Technician"])
        st.write("**Frequency:**", selected["Frequency"])
        st.write("**Status:**", selected["Status"])
    if st.button("Generate Work Order"):

        work_order_id = insert_work_order(

            product_id=selected["Product ID"],

            machine_type=selected["Machine Type"],

            air_temperature=0,

            process_temperature=0,

            rpm=0,

            torque=0,

            tool_wear=0,

            machine_failure="No",

            priority="Medium",

            maintenance_type=selected["Maintenance Type"],

            engineer=selected["Technician"]

        )

        st.success("✅ Preventive Work Order Generated!")

        st.info(f"Work Order ID : WO-{work_order_id}")
    st.markdown("---")
    st.header("🤖 AI-Based Maintenance Recommendation")
    schedule_ids = preventive_df["Schedule ID"].tolist()

    if len(schedule_ids) == 0:

        st.info("No preventive maintenance schedules found.")

    else:

        selected_schedule = st.selectbox(
            "Select Schedule",
            schedule_ids,
            key="ai_schedule"
        )

        selected = preventive_df[
            preventive_df["Schedule ID"] == selected_schedule
        ].iloc[0]
    if st.button("Generate AI Recommendation", width="stretch"):

        prompt = f"""
        You are an Industrial Predictive Maintenance AI.

        Analyze this preventive maintenance schedule.

        Product ID : {selected['Product ID']}
        Machine Type : {selected['Machine Type']}
        Maintenance Type : {selected['Maintenance Type']}
        Frequency : {selected['Frequency']}
        Technician : {selected['Technician']}
        Next Due Date : {selected['Next Due Date']}
        Checklist : {selected['Checklist']}
        Current Status : {selected['Status']}

        Provide:

        1. Machine Health
        2. Maintenance Priority
        3. Recommended Actions
        4. Components to Inspect
        5. Estimated Downtime
        6. Safety Precautions
        7. Overall Recommendation

        Keep the response professional.
        """
        with st.spinner("Generating AI Recommendation..."):

            response = ollama.chat(

                model="qwen2.5:1.5b",

                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]

            )

            recommendation = response["message"]["content"]
            st.subheader("AI Recommendation")

            st.markdown(recommendation)