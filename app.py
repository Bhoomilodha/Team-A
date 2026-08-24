import streamlit as st

# -------------------------------------------------
# Page Configuration
# -------------------------------------------------
st.set_page_config(
    page_title="AI-Powered Predictive Maintenance Dashboard",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------------------------------------
# Title
# -------------------------------------------------
st.title("⚙️ AI-Powered Predictive Maintenance Dashboard")

st.markdown("""
### Welcome to the Predictive Maintenance System

This application analyzes industrial machine sensor data and provides
interactive visualizations, machine health monitoring, AI-powered maintenance
recommendations, work order management, and preventive maintenance scheduling
using Large Language Models (LLMs).
""")

st.divider()

# -------------------------------------------------
# Project Overview
# -------------------------------------------------
st.header("📌 Project Overview")

st.write("""
The **AI-Powered Predictive Maintenance Dashboard** is an intelligent industrial
maintenance management system designed to monitor machine health, predict
machine failures, automate preventive maintenance scheduling, and assist
maintenance engineers through Artificial Intelligence.

The application integrates data analytics, interactive visualization,
AI-generated maintenance recommendations, work order management,
and preventive maintenance scheduling into a single platform,
helping industries reduce unexpected downtime, improve productivity,
and optimize maintenance operations.

### Technologies Used

- 🐍 Python
- 📊 Streamlit
- 🐼 Pandas
- 📈 Plotly
- 🤖 Ollama + Llama 3.2
- 🗄 SQLite Database
""")

st.divider()

# -------------------------------------------------
# Project Modules
# -------------------------------------------------
st.header("📂 Project Modules")

col1, col2 = st.columns(2)

with col1:

    st.info("""
### 📊 Dashboard

• KPI Cards

• Machine Statistics

• Failure Rate Analysis

• Interactive Charts
""")

    st.success("""
### 📈 EDA & Visualization

• Dataset Overview

• Statistical Summary

• Correlation Analysis

• Interactive Graphs
""")

    st.warning("""
### 📝 Work Order Creation

• Create Work Orders

• Assign Engineers

• Set Priority

• Store Maintenance Requests
""")

    st.success("""
### 🛠 Preventive Maintenance

• Maintenance Scheduling

• Technician Assignment

• Maintenance Calendar

• Maintenance History

• AI Recommendations
""")

with col2:

    st.warning("""
### 🔍 Machine Explorer

• Search Machine

• Machine Health Score

• Sensor Readings

• Failure Indicators
""")

    st.error("""
### 🤖 AI Maintenance Assistant

• AI Maintenance Reports

• Root Cause Analysis

• Risk Assessment

• Preventive Maintenance Suggestions
""")

    st.info("""
### 📋 Work Order Management

• Search Work Orders

• Update Status

• Delete Work Orders

• Download Work Orders
""")

st.divider()
# -------------------------------------------------
# Dataset Information
# -------------------------------------------------
st.header("📁 Dataset Information")

st.markdown("""
The application uses the **AI4I Predictive Maintenance Dataset**, which contains real industrial machine sensor data.

### Features Available

- UDI
- Product ID
- Machine Type (L / M / H)
- Air Temperature
- Process Temperature
- Rotational Speed
- Torque
- Tool Wear
- Machine Failure
- Tool Wear Failure (TWF)
- Heat Dissipation Failure (HDF)
- Power Failure (PWF)
- Overstrain Failure (OSF)
- Random Failure (RNF)
""")

st.divider()

# -------------------------------------------------
# Application Workflow
# -------------------------------------------------
st.header("🔄 Application Workflow")

st.markdown("""
### Step 1
📊 Analyze machine performance using the **Dashboard**.

### Step 2
📈 Explore machine sensor data through **EDA & Visualization**.

### Step 3
🔍 Inspect individual machines and monitor their health using **Machine Explorer**.

### Step 4
🤖 Generate AI-powered maintenance reports using the **AI Maintenance Assistant**.

### Step 5
📝 Create maintenance work orders and assign technicians using **Work Order Creation**.

### Step 6
📋 Search, update, delete, and download maintenance requests using **Work Order Management**.

### Step 7
🛠 Schedule preventive maintenance, assign technicians, monitor upcoming and overdue maintenance, generate preventive work orders, maintain maintenance history, and receive AI-powered maintenance recommendations using the **Preventive Maintenance Module**.
""")

st.divider()

# -------------------------------------------------
# Key Features
# -------------------------------------------------
st.header("⭐ Key Features")

left, right = st.columns(2)

with left:

    st.success("""
✔ Predictive Maintenance Dashboard

✔ Machine Health Monitoring

✔ Interactive Visualizations

✔ Failure Analysis

✔ Exploratory Data Analysis

✔ AI-Powered Maintenance Reports
""")

with right:

    st.success("""
✔ Work Order Creation

✔ Work Order Management

✔ Preventive Maintenance Scheduling

✔ Maintenance Calendar

✔ AI-Based Preventive Maintenance

✔ SQLite Database Integration
""")

st.divider()

# -------------------------------------------------
# Project Benefits
# -------------------------------------------------
st.header("🎯 Project Benefits")

st.markdown("""
- Reduce unexpected machine failures.
- Improve maintenance planning and scheduling.
- Assist engineers with AI-generated maintenance recommendations.
- Track maintenance history and work orders efficiently.
- Increase equipment reliability and operational efficiency.
- Support preventive maintenance strategies through data-driven insights.
""")

st.divider()

# -------------------------------------------------
# Footer
# -------------------------------------------------
st.success(
    "✅ Use the navigation menu on the left sidebar to explore all seven project modules."
)

st.caption(
    "Developed using Python • Streamlit • Pandas • Plotly • SQLite • Ollama • Llama 3.2"
)