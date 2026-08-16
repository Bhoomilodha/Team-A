import streamlit as st
import pandas as pd
from datetime import datetime
from src.data import load_data, fetch_diagnostic_brief, get_financial_loss_rate
from src.components import (
    render_page_title, 
    render_kpi_card, 
    render_empty_state, 
    render_divider,
    get_status_badge_html
)

def run_ai_assistant():
    """
    Renders Module 4: AI Maintenance Assistant - Dedicated Diagnostics Console.
    Allows selecting any asset tag, inspecting telemetry indicators, and triggering
    an on-demand deep-dive diagnostic report using the local Ollama LLM engine.
    """
    st.session_state["active_page_title"] = "AI Maintenance Assistant"
    # 1. Load dataset
    try:
        with st.spinner("Connecting Telemetry Data Stream..."):
            df = load_data()
    except Exception as e:
        st.error(f"Operational Data Connection Interrupted: {e}")
        return

    # 2. Page Header
    render_page_title(title="AI Maintenance Assistant", category="AI DIAGNOSTICS & RELIABILITY")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    header_html = f"""
    <div class="fade-in-container" style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 8px; padding: 12px 18px; margin-bottom: 24px; box-shadow: 0 1px 3px rgba(44,53,57,0.03);">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
            <div style="font-size: 13px; color: #60686B;">
                <strong>AI Inference Console</strong> &nbsp;|&nbsp; On-demand deep-dive diagnostics powered by local Ollama engine.
            </div>
            <div style="font-size: 11px; font-weight: 600; color: #8C7D70; text-transform: uppercase;">
                System Time: {now_str}
            </div>
        </div>
    </div>
    """
    st.markdown(header_html, unsafe_allow_html=True)

    # 3. Asset Selection Controls
    st.markdown("<h4 style='font-size:14px; font-weight: 600; color: #2C3539; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.05em;'>Select Machine Node</h4>", unsafe_allow_html=True)
    
    asset_list = sorted(df['product_id'].dropna().unique())
    
    # Pre-select initial asset if passed via query params or session state
    default_index = 0
    if "selected_machine_id" in st.session_state and st.session_state["selected_machine_id"] in asset_list:
        default_index = asset_list.index(st.session_state["selected_machine_id"])
        
    ctrl_col1, ctrl_col2 = st.columns([2, 1])
    with ctrl_col1:
        selected_asset_id = st.selectbox(
            "Target Asset ID",
            options=asset_list,
            index=default_index,
            key="ai_page_asset_select"
        )
    with ctrl_col2:
        selected_model = st.selectbox(
            "Local LLM Engine",
            options=["llama3.2"],
            help="Standardized enterprise model: llama3.2."
        )

    # Extract target asset record
    machine_data = df[df['product_id'] == selected_asset_id]
    if machine_data.empty:
        render_empty_state("Asset Telemetry Unavailable", "Selected product ID does not exist in registry.", icon_type="alert")
        return

    row = machine_data.iloc[0]
    has_failure = row['failure'] == 1
    loss_rate = get_financial_loss_rate(row['type'])

    # Health score computation
    if has_failure:
        health_score = 0.0
        health_status = "CRITICAL"
        health_color = "#B83E3E"
    else:
        wear_penalty = min(30.0, (row['tool_wear'] / 200.0) * 30.0)
        torque_penalty = min(30.0, (abs(row['torque'] - 40.0) / 25.0) * 30.0)
        temp_diff = row['process_temp'] - row['air_temp']
        temp_penalty = min(20.0, (temp_diff / 8.6) * 20.0)
        speed_penalty = min(20.0, (abs(row['rpm'] - 1500.0) / 1500.0) * 20.0)
        
        health_score = round(max(0.0, 100.0 - wear_penalty - torque_penalty - temp_penalty - speed_penalty), 1)
        if health_score >= 90.0:
            health_status = "EXCELLENT"
            health_color = "#1C7A54"
        elif health_score >= 70.0:
            health_status = "GOOD"
            health_color = "#8C7D70"
        elif health_score >= 50.0:
            health_status = "MONITOR"
            health_color = "#D47A2A"
        else:
            health_status = "CRITICAL"
            health_color = "#B83E3E"

    # 4. Telemetry Highlights Snapshot Card
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="kpi-container" style="padding: 20px; border-left: 4px solid {health_color}; margin-bottom: 20px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                <span style="font-size: 16px; font-weight: 700; color: #2C3539;">Asset Telemetry Profile: {row['product_id']}</span>
                {get_status_badge_html(row['status'])}
            </div>
            <div style="display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 16px; font-size: 12.5px; color: #60686B;">
                <div><strong>Class:</strong> {row['type_desc']}</div>
                <div><strong>Health Score:</strong> <span style="font-weight: 600; color: {health_color};">{health_score}% ({health_status})</span></div>
                <div><strong>Risk Index:</strong> {row['risk_score']}%</div>
                <div><strong>Downtime Rate:</strong> ${loss_rate:.1f}/min</div>
            </div>
            <div style="display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 16px; font-size: 12.5px; color: #60686B; margin-top: 8px;">
                <div><strong>Speed:</strong> {int(row['rpm'])} RPM</div>
                <div><strong>Torque:</strong> {row['torque']:.1f} Nm</div>
                <div><strong>Tool Wear:</strong> {int(row['tool_wear'])} min</div>
                <div><strong>Process Delta:</strong> {(row['process_temp'] - row['air_temp']):.1f} K</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 5. Diagnostic Trigger Button
    cache_key = f"page_ai_diag_{row['product_id']}"
    
    generate_clicked = st.button("Generate AI Diagnostic Brief", use_container_width=True, type="primary")

    if generate_clicked:
        # Purge stale cache key
        if cache_key in st.session_state:
            del st.session_state[cache_key]

        sensor_payload = {
            "product_id": row["product_id"],
            "type_desc": row["type_desc"],
            "air_temp": row["air_temp"],
            "process_temp": row["process_temp"],
            "rpm": row["rpm"],
            "torque": row["torque"],
            "tool_wear": row["tool_wear"],
            "failure": row["failure"],
            "twf": row["twf"],
            "hdf": row["hdf"],
            "pwf": row["pwf"],
            "osf": row["osf"],
            "rnf": row["rnf"],
            "risk_score": row["risk_score"],
            "health_score": health_score
        }

        with st.spinner("Executing Local LLM Inference Engine (Ollama llama3.2)..."):
            report_text = fetch_diagnostic_brief(sensor_payload, model_name=selected_model)
            if report_text.startswith("ERROR:"):
                st.error(report_text)
            else:
                st.session_state[cache_key] = report_text

    # 6. Render Diagnostic Brief Output
    if cache_key in st.session_state and st.session_state[cache_key]:
        report = st.session_state[cache_key]
        st.markdown("<div style='margin-top: 24px; border-top: 2px solid #E5E3DF; padding-top: 20px;'></div>", unsafe_allow_html=True)
        st.info("💡 **Local Inference Diagnostics Complete**: Structured Report generated successfully via Ollama.")
        st.markdown(report)

    # Footer
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown(
        """
        <div style="border-top: 1px solid #E5E3DF; padding-top: 16px; text-align: center; font-size: 11px; color: #8C7D70; font-weight: 500;">
            FactoryLens Operating Console &nbsp;|&nbsp; Module 4 AI Diagnostics Engine &nbsp;|&nbsp; SCADA Server Sync: Nominal
        </div>
        """,
        unsafe_allow_html=True
    )
