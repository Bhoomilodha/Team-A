import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import numpy as np
from src.data import load_data, get_financial_loss_rate
from src.components import (
    render_page_title, 
    render_kpi_card, 
    render_empty_state, 
    render_divider,
    get_status_badge_html
)

def run_explorer():
    """
    Renders Module 3: Machine Explorer - Diagnostic Console (Phase 4B)
    Implements Dynamic Health Status scoring, Failure Analysis rules,
    Maintenance Recommendation Engine, Risk Indicators, and Summary Reports.
    """
    st.session_state["active_page_title"] = "Machine Explorer"
    # 1. Load cached dataset with loading spinner
    try:
        with st.spinner("Connecting Live SCADA Data Nodes..."):
            df = load_data()
    except Exception as e:
        st.error(f"Operational Data Connection Interrupted: {e}")
        return

    # Header Section
    render_page_title(title="Asset Diagnostic & Investigation Workspace", category="ASSET DIAGNOSTICS")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    header_html = f"""
    <div class="fade-in-container" style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 8px; padding: 12px 18px; margin-bottom: 24px; box-shadow: 0 1px 3px rgba(44,53,57,0.03);">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
            <div style="font-size: 13px; color: #60686B;">
                <strong>Diagnostics Console</strong> &nbsp;|&nbsp; High-resolution physical telemetry analysis.
            </div>
            <div style="font-size: 11px; font-weight: 600; color: #8C7D70; text-transform: uppercase;">
                Node Time: {now_str}
            </div>
        </div>
    </div>
    """
    st.markdown(header_html, unsafe_allow_html=True)

    # 2. Check for incoming URL Deep-Link parameter
    query_id = st.query_params.get("machine_id", "")

    # Initialize search state with fallback to primary dataset asset ID
    default_asset = df['product_id'].iloc[0] if not df.empty else "L47181"
    if "active_search_id" not in st.session_state or not st.session_state["active_search_id"]:
        st.session_state["active_search_id"] = query_id if query_id else default_asset

    # Sidebar Deep Link Navigation Back-Link
    if st.sidebar.button("◀ Back to Fleet View", use_container_width=True):
        st.query_params.clear()
        st.session_state["active_search_id"] = ""
        st.rerun()

    st.sidebar.markdown("<hr style='margin: 15px 0; border-color: #E5E3DF;'>", unsafe_allow_html=True)
    st.sidebar.markdown("<h3 style='font-size: 11px; font-weight: 700; color: #8C7D70; text-transform: uppercase; letter-spacing:0.05em;'>Console Search</h3>", unsafe_allow_html=True)

    # Search Experience Form in Sidebar (Engineering Console Interface)
    with st.sidebar.form(key="search_form"):
        search_input = st.text_input(
            "Search Asset ID:",
            value=st.session_state["active_search_id"],
            placeholder="e.g. L47181, M14860..."
        ).strip()
        
        search_cols = st.columns(2)
        with search_cols[0]:
            submit_search = st.form_submit_button("Search", use_container_width=True)
        with search_cols[1]:
            reset_search = st.form_submit_button("Reset", use_container_width=True)

    if reset_search:
        st.query_params.clear()
        st.session_state["active_search_id"] = ""
        st.rerun()

    if submit_search:
        st.session_state["active_search_id"] = search_input
        if search_input:
            st.query_params["machine_id"] = search_input
        else:
            st.query_params.clear()
        st.rerun()

    active_id = st.session_state["active_search_id"]

    # 3. Empty State Check (If no search has been initiated yet)
    if not active_id:
        render_empty_state(
            message="Asset Telemetry Pipeline Inactive",
            subtitle="Please enter a valid Product ID in the Console Search sidebar (e.g., L47181 or M14860) to connect live sensor feeds.",
            icon_type="search"
        )
        return

    # 4. Search Validation
    machine_data = df[df['product_id'] == active_id]
    
    if machine_data.empty:
        # Professional Error State for Invalid ID
        st.markdown(
            f"""
            <div class="kpi-container kpi-indicator-failure" style="border-left-width: 4px; padding: 20px; margin-bottom: 20px;">
                <div style="font-size: 15px; font-weight: 700; color: #B83E3E; margin-bottom: 6px;">Invalid Asset Identifier</div>
                <div style="font-size: 13px; color: #60686B; line-height: 1.5;">
                    The identifier <strong>"{active_id}"</strong> does not map to any active telemetry node in the database.<br>
                    Please verify your product serial and try again. (Example search IDs: <code>L47181</code> or <code>M14860</code>).
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        render_empty_state(
            message="No Telemetry Streams Available",
            subtitle="Verify asset registration codes in your production log before re-submitting.",
            icon_type="alert"
        )
        return

    # Extract active machine variables
    row = machine_data.iloc[0]
    has_failure = row['failure'] == 1
    loss_rate = get_financial_loss_rate(row['type'])

    # FEATURE 1: Dynamic Health Status Calculation (Individual Asset Health 0-100)
    if has_failure:
        health_score = 0.0
        health_status = "CRITICAL"
        health_color = "#B83E3E"  # Crimson Red
        health_state = "failure"
        health_explanation = "Active critical failure detected. Lock out tag out asset immediately to prevent tool and motor damage."
    else:
        # Penalties based on standard limits
        wear_penalty = min(30.0, (row['tool_wear'] / 200.0) * 30.0)
        torque_penalty = min(30.0, (abs(row['torque'] - 40.0) / 25.0) * 30.0)
        temp_diff = row['process_temp'] - row['air_temp']
        temp_penalty = min(20.0, (temp_diff / 8.6) * 20.0)
        speed_penalty = min(20.0, (abs(row['rpm'] - 1500.0) / 1500.0) * 20.0)
        
        health_score = round(max(0.0, 100.0 - wear_penalty - torque_penalty - temp_penalty - speed_penalty), 1)
        
        if health_score >= 90.0:
            health_status = "EXCELLENT"
            health_color = "#1C7A54"  # Sage Green
            health_state = "optimal"
            health_explanation = "All systems functioning within nominal design limits. Spindle bearings and tool elements show standard wear."
        elif health_score >= 70.0:
            health_status = "GOOD"
            health_color = "#8C7D70"  # Muted Bronze
            health_state = "optimal"
            health_explanation = "Nominal performance maintained. Elevated wear indices observed; monitor torque trends."
        elif health_score >= 50.0:
            health_status = "MONITOR"
            health_color = "#D47A2A"  # Copper Orange
            health_state = "warning"
            health_explanation = "Sensor deviations detected. High tool wear or torque resistance is reducing health yield."
        else:
            health_status = "CRITICAL"
            health_color = "#B83E3E"
            health_state = "failure"
            health_explanation = "Severe mechanical fatigue. Imminent failure danger. Schedule immediate tooling checks."

    # FEATURE 4: Machine Risk Indicator Classification
    if has_failure or health_score < 50.0:
        risk_level = "HIGH RISK"
        risk_color = "#B83E3E"
        risk_badge_class = "badge-failure"
        risk_explanation = "High risk of production loss. Downtime loss rate of ${loss_rate:.1f}/min is actively compiling."
    elif health_score < 80.0:
        risk_level = "MEDIUM RISK"
        risk_color = "#D47A2A"
        risk_badge_class = "badge-warning"
        risk_explanation = "Medium risk of failure within next 24-48 hours. Schedule preventative service."
    else:
        risk_level = "LOW RISK"
        risk_color = "#1C7A54"
        risk_badge_class = "badge-optimal"
        risk_explanation = "Low operational risk. Spindle torque and heat dissipation are stable."

    # 5. Page Layout Grid
    workspace_cols = st.columns([2, 1])

    # Left Column: Machine Details and Live Sensors
    with workspace_cols[0]:
        # Machine Summary Card
        st.markdown(
            f"""
            <div class="kpi-container" style="padding: 20px; margin-bottom: 24px;">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px;">
                    <span style="font-size: 18px; font-weight: 700; color: #2C3539; letter-spacing: -0.02em;">Asset Profile: {row['product_id']}</span>
                    {get_status_badge_html(row['status'])}
                </div>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; font-size: 13px; color: #60686B;">
                    <div><strong>Asset Serial:</strong> {row['product_id']}-{row['udi']}</div>
                    <div><strong>Hardware Class:</strong> {row['type_desc']}</div>
                    <div><strong>Asset Health Index:</strong> {health_score}%</div>
                    <div><strong>Dynamic Risk Score:</strong> {row['risk_score']}%</div>
                    <div><strong>Installation Baseline:</strong> UDI-{row['udi']} (Standard Run)</div>
                    <div><strong>Downtime Loss Weight:</strong> ${loss_rate:.1f}/minute of outage</div>
                </div>
            </div>
            """, 
            unsafe_allow_html=True
        )

        # Sensor Information Dials (Reusable Metric Grid)
        st.markdown("<h4 style='font-size:14px; font-weight: 600; color: #2C3539; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.05em;'>Live Telemetry Streams</h4>", unsafe_allow_html=True)
        sensor_cols = st.columns(3)
        
        # Air Temp Metric
        with sensor_cols[0]:
            air_state = "warning" if row['air_temp'] >= 302 else "optimal"
            render_kpi_card(
                label="Air Temp",
                value=f"{row['air_temp']:.1f} K",
                trend="Process delta baseline",
                state=air_state
            )
            
        # Process Temp Metric
        with sensor_cols[1]:
            temp_diff = row['process_temp'] - row['air_temp']
            temp_state = "failure" if temp_diff >= 8.6 else ("warning" if temp_diff >= 8.0 else "optimal")
            render_kpi_card(
                label="Process Temp",
                value=f"{row['process_temp']:.1f} K",
                trend=f"Delta: {temp_diff:.1f} K",
                is_positive=temp_diff < 8.0,
                state=temp_state
            )
            
        # Rotational Speed Metric
        with sensor_cols[2]:
            rpm_state = "warning" if row['rpm'] > 1800 or row['rpm'] < 1300 else "optimal"
            render_kpi_card(
                label="Speed (RPM)",
                value=f"{int(row['rpm']):,}",
                trend="Target range: 1300-1800",
                is_positive=1300 <= row['rpm'] <= 1800,
                state=rpm_state
            )

        st.markdown("<br>", unsafe_allow_html=True)
        
        sensor_cols_2 = st.columns(2)
        # Torque Metric
        with sensor_cols_2[0]:
            torque_state = "failure" if row['torque'] >= 65.0 or row['torque'] <= 15.0 else ("warning" if row['torque'] >= 50.0 else "optimal")
            render_kpi_card(
                label="Torque",
                value=f"{row['torque']:.1f} Nm",
                trend="Limits: 15.0 - 65.0 Nm",
                is_positive=15.0 < row['torque'] < 65.0,
                state=torque_state
            )
            
        # Tool Wear Metric
        with sensor_cols_2[1]:
            wear_state = "failure" if row['tool_wear'] >= 200 else ("warning" if row['tool_wear'] >= 170 else "optimal")
            render_kpi_card(
                label="Tool Wear",
                value=f"{int(row['tool_wear'])} min",
                trend="Replacement limit: 200m",
                is_positive=row['tool_wear'] < 170,
                state=wear_state
            )

    # Right Column: Machine Snapshot and Failure Analysis
    with workspace_cols[1]:
        # Engineering Condition Report
        st.markdown("<h4 style='font-size:14px; font-weight: 600; color: #2C3539; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.05em;'>Engineering Condition Report</h4>", unsafe_allow_html=True)
        
        condition_comments = []
        if has_failure:
            condition_comments.append(f"🔴 <strong>CRITICAL FAULT:</strong> Node has registered a mechanical failure. Telemetry parameters are out-of-tolerance. Maintenance dispatch is required.")
        else:
            condition_comments.append(f"🟢 <strong>OPERATIONAL:</strong> Node is functioning within design parameters. Dynamic health score is {health_score}%.")
            
        if row['tool_wear'] >= 180:
            condition_comments.append(f"⚠️ <strong>WEAR WARNING:</strong> Tool wear index ({int(row['tool_wear'])} min) is approaching wear limits. Schedule tool changes next shift.")
            
        if row['torque'] >= 55.0:
            condition_comments.append(f"⚠️ <strong>LOAD ALERT:</strong> High torque values ({row['torque']:.1f} Nm) indicate elevated structural friction on the spindle assembly.")
            
        if temp_diff >= 8.0:
            condition_comments.append(f"⚠️ <strong>THERMAL STRESS:</strong> Process-air temp delta ({temp_diff:.1f} K) indicates poor heat dissipation.")

        if not has_failure and row['tool_wear'] < 180 and row['torque'] < 55.0 and temp_diff < 8.0:
            condition_comments.append("✓ Telemetry vectors are stable. No active signs of thermal, stress, or wear warnings.")

        comments_html = "<br><br>".join(condition_comments)

        st.markdown(
            f"""
            <div class="kpi-container" style="padding: 20px; border-top: 4px solid {health_color}; background-color: rgba(255, 255, 255, 0.7); height: 100%;">
                <div style="font-size: 13px; font-weight: 700; color: #2C3539; margin-bottom: 12px;">Active Operations Summary</div>
                <div style="font-size: 13px; color: #60686B; line-height: 1.6;">
                    {comments_html}
                </div>
                <div style="margin-top: 24px; font-size: 11px; color: #8C7D70; border-top: 1px solid #E5E3DF; padding-top: 12px; font-family: monospace;">
                    SCADA Frame Registry:<br>
                    UID: {row['udi']}<br>
                    Risk Code: {row['risk_score']}%<br>
                    State: {row['status']}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    # FEATURE 2: Failure Analysis Panel (Rule-Based Diagnostics Engine)
    render_divider()
    st.markdown("<h3 style='font-size: 16px; font-weight: 600; color: #2C3539; margin-bottom: 16px;'>High-Fidelity Failure Diagnosis & Recommendations</h3>", unsafe_allow_html=True)
    
    diagnostic_cols = st.columns(3)
    
    with diagnostic_cols[0]:
        # Dynamic Health Status & Risk Card
        st.markdown(
            f'<div class="kpi-container kpi-indicator-{health_state}" style="padding: 20px; height: 100%;">'
            f'<div style="font-size: 11px; font-weight: 700; color: #8C7D70; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px;">Machine Health Status</div>'
            f'<div style="display: flex; align-items: baseline; gap: 12px; margin-bottom: 8px;">'
            f'<span style="font-size: 38px; font-weight: 300; color: #2C3539; line-height: 1;">{health_score}%</span>'
            f'<span style="font-size: 13px; font-weight: 700; color: {health_color}; letter-spacing: 0.05em;">{health_status}</span>'
            f'</div>'
            f'<div style="font-size: 12px; color: #60686B; line-height: 1.5; margin-bottom: 12px;">{health_explanation}</div>'
            f'<div style="border-top: 1px solid #E5E3DF; padding-top: 12px; margin-top: auto;">'
            f'<div style="font-size: 10px; font-weight: 700; color: #8C7D70; text-transform: uppercase; margin-bottom: 4px;">Dynamic Risk Indicator</div>'
            f'<span class="badge {risk_badge_class}">{risk_level}</span>'
            f'<div style="font-size: 11px; color: #60686B; margin-top: 6px; line-height: 1.4;">{risk_explanation}</div>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True
        )



    with diagnostic_cols[1]:
        # Failure Analysis Panel
        factors = []
        observations = []
        impact = "Operational state is normal. No production loss expected."
        
        if has_failure:
            impact = f"🔴 Spindle lockdown triggered. Lost yield rate at ${loss_rate:.1f}/minute."
            if row['twf'] == 1:
                factors.append("Tool wear degradation limit exceeded.")
                observations.append(f"Tool wear reading of {int(row['tool_wear'])} min meets/exceeds 200m design capacity.")
            if row['hdf'] == 1:
                factors.append("Poor thermal heat dissipation.")
                observations.append(f"Process-air temperature delta reached {temp_diff:.2f} K (limit 8.6 K).")
            if row['pwf'] == 1:
                factors.append("Power loading imbalance.")
                power_kw = (row['torque'] * row['rpm'] * 2 * np.pi) / (60 * 1000)
                observations.append(f"Kinetic power draws at {power_kw:.2f} kW (limits exceeded).")
            if row['osf'] == 1:
                factors.append("Overstrain structural overload.")
                observations.append(f"Combined tool wear ({int(row['tool_wear'])}m) and torque ({row['torque']:.1f} Nm) exceeded failure limits.")
            if row['rnf'] == 1:
                factors.append("Random signal interference.")
                observations.append("Diagnostics registers show statistical sensor variance.")
        else:
            # Pre-emptive flags
            if row['tool_wear'] >= 170:
                factors.append("Approaching tool wear limits.")
                observations.append(f"Tool wear stands at {int(row['tool_wear'])} min (85% warning threshold).")
            if row['torque'] >= 50.0:
                factors.append("Elevated bearing load resistance.")
                observations.append(f"Torque drag stands at {row['torque']:.1f} Nm (safe bounds < 50 Nm).")
            if temp_diff >= 8.0:
                factors.append("Increasing thermal gradients.")
                observations.append(f"Process temperature diff is {temp_diff:.1f} K (safe bounds < 8.0 K).")
                
        if not factors:
            factors.append("None. All structural parameters running nominal.")
            observations.append("Friction, speed, and thermal parameters matching design coefficients.")

        factors_list = "".join([f"<li>{f}</li>" for f in factors])
        obs_list = "".join([f"<li>{o}</li>" for o in observations])

        st.markdown(
            f"""
            <div class="kpi-container" style="padding: 20px; height: 100%;">
                <div style="font-size: 11px; font-weight: 700; color: #8C7D70; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 8px;">Failure Diagnostics Analysis</div>
                <div style="font-size: 12px; color: #2C3539; margin-bottom: 8px;">
                    <strong>Contributing Factors:</strong>
                    <ul style="margin: 4px 0 0 0; padding-left: 16px; color:#60686B;">{factors_list}</ul>
                </div>
                <div style="font-size: 12px; color: #2C3539; margin-bottom: 8px;">
                    <strong>Telemetry Observations:</strong>
                    <ul style="margin: 4px 0 0 0; padding-left: 16px; color:#60686B;">{obs_list}</ul>
                </div>
                <div style="border-top: 1px solid #E5E3DF; padding-top: 8px; margin-top: auto; font-size: 12px; color: #2C3539;">
                    <strong>Operational Impact:</strong><br>
                    <span style="color:#60686B; font-size:11px; line-height:1.4; display:block; margin-top:2px;">{impact}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with diagnostic_cols[2]:
        # FEATURE 3: Maintenance Recommendation Engine
        rec_title = "Continue Normal Operation"
        rec_color = "#1C7A54"
        rec_desc = "No physical intervention required. Spindle alignment, motor loading, and cooling lines are stable."
        safety_notice = "Standard factory floor safety gear required during runtime."
        
        if has_failure:
            rec_title = "Immediate Maintenance Recommended"
            rec_color = "#B83E3E"
            rec_desc = "🔴 <strong>CRITICAL FAULT:</strong> Lockdown active. Disconnect spindle motor immediately. Inspect bearing tolerances and clean tool mounts before reset."
            safety_notice = "Follow high-voltage Lock Out Tag Out (LOTO) safety protocol before clearing cabinet codes."
        elif row['tool_wear'] >= 180:
            rec_title = "Inspect Tool Wear (High Wear)"
            rec_color = "#D47A2A"
            rec_desc = "⚠️ Tool wear accumulation has exceeded safety warning thresholds. Schedule spindle replacement at the end of the active shift."
            safety_notice = "Lock out motor during tool bit exchanges."
        elif row['torque'] >= 50.0:
            rec_title = "Investigate High Spindle Torque"
            rec_color = "#D47A2A"
            rec_desc = "⚠️ High torque resistance suggests increased physical friction. Inspect rotor assembly and spindle bearing lubrication."
            safety_notice = "Verify speed limits are calibrated correctly before restart."
        elif temp_diff >= 8.0:
            rec_title = "Schedule Preventive Maintenance"
            rec_color = "#8C7D70"
            rec_desc = "⚠️ Thermal gradients indicate reduced cooling efficiency. Inspect coolant vents and air filter grids."
            safety_notice = "Observe heat warnings before servicing thermal wells."

        st.markdown(
            f'<div class="kpi-container" style="padding: 20px; height: 100%;">'
            f'<div style="font-size: 11px; font-weight: 700; color: #8C7D70; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 8px;">Recommendation Engine</div>'
            f'<div style="font-size: 14px; font-weight: 700; color: {rec_color}; margin-bottom: 6px;">{rec_title}</div>'
            f'<div style="font-size: 12px; color: #60686B; line-height: 1.5; margin-bottom: 12px;">{rec_desc}</div>'
            f'<div style="border-top: 1px solid #E5E3DF; padding-top: 12px; margin-top: auto; font-size: 11px; color: #8C7D70;">'
            f'<div style="font-weight: 700; text-transform: uppercase; margin-bottom: 4px;">Safety Directive</div>'
            f'<span style="color:#60686B; line-height:1.4; display:block;">{safety_notice}</span>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True
        )



    # FEATURE 5: Machine Summary Report (10-Second Engineering Summary)
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<h4 style='font-size:14px; font-weight: 600; color: #2C3539; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.05em;'>Machine Diagnostics Summary Report</h4>", unsafe_allow_html=True)
    
    summary_html = f"""
    <div class="insight-panel" style="border-left: 4px solid {health_color}; background-color: rgba(255, 255, 255, 0.7); margin-top: 0;">
        <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; font-size: 13px; color: #2C3539; margin-bottom: 12px; padding-bottom: 12px; border-bottom: 1px solid #E5E3DF;">
            <div>
                <strong>Asset ID:</strong> {row['product_id']}<br>
                <strong>Operational Status:</strong> <span style="font-weight: 600; color: {health_color};">{health_status}</span>
            </div>
            <div>
                <strong>Machine Health:</strong> <span style="font-weight: 600; color: {health_color};">{health_score}%</span><br>
                <strong>Risk Category:</strong> <span style="font-weight: 600; color: {risk_color};">{risk_level}</span>
            </div>
            <div>
                <strong>Financial Loss Weight:</strong><br>
                ${loss_rate:.1f}/minute downtime
            </div>
        </div>
        <div style="font-size: 12px; color: #60686B; line-height: 1.6;">
            <strong>Sensor Highlights:</strong> Process delta is {temp_diff:.1f} K, speed register is {int(row['rpm'])} RPM, torque load is {row['torque']:.1f} Nm, tool wear is {int(row['tool_wear'])} minutes.<br>
            <strong>Maintenance Directive:</strong> {rec_desc}
        </div>
    </div>
    """
    st.markdown(summary_html, unsafe_allow_html=True)

    # FEATURE 6: Maintenance Integration - Active Work Orders List
    from src.data import get_work_orders, create_work_order
    
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<h4 style='font-size:14px; font-weight: 600; color: #2C3539; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.05em;'>Active Maintenance Work Orders</h4>", unsafe_allow_html=True)
    
    try:
        df_all_orders = get_work_orders()
        asset_orders = df_all_orders[df_all_orders['product_id'] == row['product_id']]
    except Exception:
        asset_orders = pd.DataFrame()
    
    if not asset_orders.empty:
        # Display active work orders in a clean grid/list
        for _, order in asset_orders.iterrows():
            status_style = "background-color: #F8D7DA; color: #721C24;"
            if order['status'] == 'Completed':
                status_style = "background-color: #D4EDDA; color: #155724;"
            elif order['status'] == 'In Progress':
                status_style = "background-color: #FFF3CD; color: #856404;"
            elif order['status'] == 'Pending':
                status_style = "background-color: #E2E3E5; color: #383D41;"
                
            st.markdown(
                f"""
                <div style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 6px; padding: 12px 16px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; box-shadow: 0 1px 2px rgba(44,53,57,0.02);">
                    <div style="font-size: 13px; color: #2C3539;">
                        <strong>Order #{order['id']}</strong> - {order['issue_type']}<br>
                        <span style="color: #8C7D70; font-size: 11.5px;">Assignee: {order['assignee']} | Deadline: {order['target_date']}</span><br>
                        <span style="color: #60686B; font-size: 12px;">"{order['description']}"</span>
                    </div>
                    <span style="font-size: 11px; font-weight: 700; text-transform: uppercase; padding: 4px 8px; border-radius: 4px; {status_style}">{order['status']}</span>
                </div>
                """,
                unsafe_allow_html=True
            )
    else:
        st.markdown(
            """
            <div style="background-color: #F5F4F0; border: 1px dashed #D5D3CF; border-radius: 6px; padding: 16px; text-align: center; font-size: 12.5px; color: #8C7D70;">
                No active maintenance work orders are currently registered for this asset.
            </div>
            """,
            unsafe_allow_html=True
        )
        
        # Action button to open work order console for this asset (always visible for every machine)
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        prio_lvl = "Critical" if has_failure else ("High" if health_score < 50.0 else ("Medium" if health_score < 70.0 else "Low"))
        
        # Clean html tags from rec_desc for text description
        rec_desc_clean = rec_desc.replace("🔴 <strong>CRITICAL FAULT:</strong> ", "").replace("⚠️ ", "").replace("<strong>", "").replace("</strong>", "")
        
        # Fetch AI diagnostics recommendations if they exist in cache
        ai_cache_key = f"diag_{row['product_id']}"
        ai_rec = st.session_state.get(ai_cache_key, "")
        
        # Map failure classification
        issue_lbl = "General Maintenance Inspection"
        if has_failure:
            if row['twf'] == 1:
                issue_lbl = "Tool Wear Failure (TWF)"
            elif row['hdf'] == 1:
                issue_lbl = "Heat Dissipation Failure (HDF)"
            elif row['pwf'] == 1:
                issue_lbl = "Power Failure (PWF)"
            elif row['osf'] == 1:
                issue_lbl = "Overstrain Failure (OSF)"
            elif row['rnf'] == 1:
                issue_lbl = "Random Failure (RNF)"
            else:
                issue_lbl = "Calibration Check"
        elif row['tool_wear'] >= 180:
            issue_lbl = "Tool Wear Failure (TWF)"
        elif temp_diff >= 8.0:
            issue_lbl = "Heat Dissipation Failure (HDF)"
        elif row['torque'] >= 50.0:
            issue_lbl = "Overstrain Failure (OSF)"
        
        open_wo_clicked = st.button("Open Work Order Console", use_container_width=True, type="primary")
        if open_wo_clicked:
            st.session_state["prefilled_work_order"] = {
                "product_id": row["product_id"],
                "machine_type": row["type_desc"],
                "quality_class": row["type"],
                "issue_type": issue_lbl,
                "health_status": f"{health_status} ({health_score}%)",
                "risk_level": risk_level,
                "priority": prio_lvl,
                "rec_action": rec_desc_clean,
                "ai_recommendation": ai_rec
            }
            st.switch_page("src/views/work_orders.py")




    # Global Page Footer
    st.markdown("<br><br>", unsafe_allow_html=True)

    st.markdown(
        """
        <div style="border-top: 1px solid #E5E3DF; padding-top: 16px; text-align: center; font-size: 11px; color: #8C7D70; font-weight: 500;">
            FactoryLens Operating Console &nbsp;|&nbsp; Asset Level Diagnostics Workspace &nbsp;|&nbsp; SCADA Server Sync: Nominal
        </div>
        """, 
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    run_explorer()
