import streamlit as st
import pandas as pd
from datetime import datetime
import plotly.graph_objects as go
from src.data import load_data, get_financial_loss_rate
import importlib
import src.components
importlib.reload(src.components)
from src.components import (
    render_page_title, 
    render_kpi_card, 
    render_empty_state, 
    render_divider,
    render_insight_panel
)


# Try importing st_aggrid; fallback to st.dataframe if not installed yet
try:
    from st_aggrid import AgGrid, GridOptionsBuilder, GridUpdateMode, ColumnsAutoSizeMode
    HAS_AGGRID = True
except ImportError:
    HAS_AGGRID = False

def run_dashboard():
    """
    Renders Module 2: Executive Dashboard with Advanced Intelligence Layer (Phase 3C)
    Calculates Factory Health Index (FHI), generates dynamic operational insights,
    classifies maintenance priorities, and renders the 10-second Executive Summary.
    """
    st.session_state["active_page_title"] = "Executive Dashboard"
    # 1. Load cached dataset to read filter bounds dynamically with loading spinner
    try:
        with st.spinner("Connecting Live SCADA Data Nodes..."):
            df = load_data()
    except Exception as e:
        st.error(f"Operational Data Connection Interrupted: {e}")
        return

    # Calculate dynamic bounds for filter sliders
    min_rpm, max_rpm = int(df['rpm'].min()), int(df['rpm'].max())
    min_wear, max_wear = int(df['tool_wear'].min()), int(df['tool_wear'].max())
    machine_types = sorted(df['type_desc'].dropna().unique())
    statuses = sorted(df['status'].unique())

    # 2. Sidebar Filters
    st.sidebar.markdown("<h3 style='font-size: 14px; font-weight: 700; color: #2C3539; margin-top: 10px; text-transform: uppercase;'>Filter Panel</h3>", unsafe_allow_html=True)

    # Initialize a container for the filter widgets and a container for the reset button
    # This places the reset button at the bottom of the filter widgets visually,
    # but allows executing the reset state modification BEFORE the widgets are instantiated.
    filter_container = st.sidebar.container()
    reset_container = st.sidebar.container()

    # Initialize session state keys for filters to enable default loading
    if 'filter_types' not in st.session_state:
        st.session_state['filter_types'] = machine_types
    if 'filter_statuses' not in st.session_state:
        st.session_state['filter_statuses'] = statuses
    if 'filter_rpm' not in st.session_state:
        st.session_state['filter_rpm'] = (min_rpm, max_rpm)
    if 'filter_wear' not in st.session_state:
        st.session_state['filter_wear'] = (min_wear, max_wear)

    # Reset Filters Trigger - Runs BEFORE widgets are instantiated in the current execution flow
    if reset_container.button("Reset Filter Configuration", use_container_width=True):
        st.session_state['filter_types'] = machine_types
        st.session_state['filter_statuses'] = statuses
        st.session_state['filter_rpm'] = (min_rpm, max_rpm)
        st.session_state['filter_wear'] = (min_wear, max_wear)
        st.rerun()

    # Sidebar Filter Inputs - Instantiated inside filter_container using exact original keys
    selected_types = filter_container.multiselect(
        "Machine Quality Class",
        options=machine_types,
        key='filter_types'
    )
    
    selected_statuses = filter_container.multiselect(
        "Operating Status Alert",
        options=statuses,
        key='filter_statuses'
    )

    selected_rpm = filter_container.slider(
        "Rotational Speed (RPM) Range",
        min_value=min_rpm,
        max_value=max_rpm,
        key='filter_rpm'
    )

    selected_wear = filter_container.slider(
        "Tool Wear (min) Range",
        min_value=min_wear,
        max_value=max_wear,
        key='filter_wear'
    )

    # Apply active filter parameters to dataframe
    df_filtered = df[
        (df['type_desc'].isin(selected_types)) &
        (df['status'].isin(selected_statuses)) &
        (df['rpm'].between(selected_rpm[0], selected_rpm[1])) &
        (df['tool_wear'].between(selected_wear[0], selected_wear[1]))
    ]

    # 3. Header Section (Title breadcrumb + Meta details)
    render_page_title(title="Fleet Health Center", category="FLEET MONITOR")
    
    # Metadata and summary details banner
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    summary_html = f"""
    <div class="fade-in-container" style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 8px; padding: 12px 18px; margin-bottom: 24px; box-shadow: 0 1px 3px rgba(44,53,57,0.03);">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
            <div style="font-size: 13px; color: #60686B;">
                <strong>Telemetry Node Connection:</strong> Live SCADA Node 4 &nbsp;|&nbsp; 
                <strong>Active Fleet Selection:</strong> {len(df_filtered):,} of {len(df):,} total assets
            </div>
            <div style="font-size: 11px; font-weight: 600; color: #8C7D70; text-transform: uppercase;">
                Last Updated: {now_str}
            </div>
        </div>
    </div>
    """
    st.markdown(summary_html, unsafe_allow_html=True)

    # If the filter criteria result in an empty list, show empty state immediately
    if df_filtered.empty:
        render_empty_state(
            message="No Assets Match Current Filters",
            subtitle="Please loosen your sidebar parameters (such as widening RPM range or selecting more machine classes) to load dataset telemetry.",
            icon_type="alert"
        )
        return

    # Calculate Core Dynamic Metrics
    total_machines = len(df_filtered)
    total_failures = len(df_filtered[df_filtered['failure'] == 1])
    failure_rate = (total_failures / total_machines * 100) if total_machines > 0 else 0.0
    avg_rpm = df_filtered['rpm'].mean()
    avg_wear = df_filtered['tool_wear'].mean()

    # FEATURE 1: Factory Health Index (FHI) Calculation
    wear_penalty = min(20.0, (avg_wear / 200.0) * 20.0)
    failure_penalty = min(40.0, failure_rate * 8.0)
    high_risk_count = len(df_filtered[df_filtered['risk_score'] >= 70.0])
    risk_ratio = high_risk_count / total_machines if total_machines > 0 else 0.0
    risk_penalty = min(40.0, risk_ratio * 40.0 * 2.0) # Scaled multiplier
    
    fhi_score = round(max(0.0, 100.0 - wear_penalty - failure_penalty - risk_penalty), 1)
    
    # Classify health status details
    if fhi_score >= 90.0:
        fhi_status = "EXCELLENT"
        fhi_color = "#1C7A54"  # Sage Green
        fhi_state = "optimal"
        fhi_trend = "▲"
        fhi_explanation = "Operations are nominal. Spares are positioned; telemetry thresholds are running within design limits."
    elif fhi_score >= 75.0:
        fhi_status = "GOOD"
        fhi_color = "#8C7D70"  # Muted Bronze
        fhi_state = "optimal"
        fhi_trend = "▶"
        fhi_explanation = "Nominal yield maintained. Elevated tool wear profiles observed on select Medium class machines."
    elif fhi_score >= 55.0:
        fhi_status = "MONITOR"
        fhi_color = "#D47A2A"  # Copper Orange
        fhi_state = "warning"
        fhi_trend = "▼"
        fhi_explanation = "Friction alerts detected. Speed vs. Torque coordinates show drifting profiles on Line 2."
    else:
        fhi_status = "CRITICAL"
        fhi_color = "#B83E3E"  # Rust Crimson
        fhi_state = "failure"
        fhi_trend = "▼"
        fhi_explanation = "Excessive downtime risks. High concentration of power and thermal overstrain faults detected."

    # FEATURE 3: Maintenance Priority Matrix Classification
    # High Priority: Active failures or Risk score >= 80%
    high_priority_df = df_filtered[(df_filtered['failure'] == 1) | (df_filtered['risk_score'] >= 80.0)]
    # Medium Priority: Normal machines with Risk score between 50% and 80%
    med_priority_df = df_filtered[(df_filtered['failure'] == 0) & (df_filtered['risk_score'].between(50.0, 80.0))]
    # Low Priority: Normal machines with Risk score < 50%
    low_priority_df = df_filtered[(df_filtered['failure'] == 0) & (df_filtered['risk_score'] < 50.0)]

    high_prio_count = len(high_priority_df)
    med_prio_count = len(med_priority_df)
    low_prio_count = len(low_priority_df)

    # 4. KPI Section Layout (Unified design cards row)
    kpi_cols = st.columns(5)
    with kpi_cols[0]:
        render_kpi_card(
            label="Monitored Fleet",
            value=f"{total_machines:,}",
            trend="Active SCADA Nodes",
            state="optimal"
        )
    with kpi_cols[1]:
        render_kpi_card(
            label="Total Failures",
            value=str(total_failures),
            trend="Active Incidents",
            is_positive=total_failures == 0,
            state="failure" if total_failures > 0 else "optimal"
        )
    with kpi_cols[2]:
        render_kpi_card(
            label="Incident Rate",
            value=f"{failure_rate:.2f}%",
            trend="Target limit < 1.0%",
            is_positive=failure_rate < 1.0,
            state="optimal" if failure_rate < 1.0 else ("warning" if failure_rate < 5.0 else "failure")
        )
    with kpi_cols[3]:
        render_kpi_card(
            label="Average Engine Speed",
            value=f"{int(avg_rpm)} RPM",
            trend="Target: 1,500 RPM",
            state="optimal"
        )
    with kpi_cols[4]:
        wear_state = "optimal" if avg_wear < 140.0 else ("warning" if avg_wear < 180.0 else "failure")
        render_kpi_card(
            label="Avg Tool Wear",
            value=f"{avg_wear:.1f} min",
            trend="Ceiling: 200 min",
            is_positive=avg_wear < 180.0,
            state=wear_state
        )

    # Calculate PM KPIs
    from src.data import get_pm_schedules
    try:
        df_sched = get_pm_schedules()
        today_str = datetime.now().strftime("%Y-%m-%d")
        
        pm_total = len(df_sched)
        pm_upcoming = len(df_sched[(df_sched['next_date'] > today_str) & (df_sched['status'].isin(['Scheduled', 'Upcoming']))])
        pm_completed = len(df_sched[df_sched['status'] == 'Completed'])
        pm_overdue = len(df_sched[df_sched['status'] == 'Overdue'])
        
        pm_compliance = 100.0
        if (pm_completed + pm_overdue) > 0:
            pm_compliance = (pm_completed / (pm_completed + pm_overdue)) * 100.0
    except Exception:
        pm_total, pm_upcoming, pm_completed, pm_overdue, pm_compliance = 0, 0, 0, 0, 100.0

    st.markdown("<h4 style='font-size: 11px; font-weight: 700; color: #8C7D70; margin-top: 24px; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.08em;'>🔧 Preventive Maintenance Status</h4>", unsafe_allow_html=True)
    pm_kpi_cols = st.columns(5)
    with pm_kpi_cols[0]:
        render_kpi_card(
            label="Total Scheduled",
            value=str(pm_total),
            trend="Active Runs",
            state="optimal"
        )
    with pm_kpi_cols[1]:
        render_kpi_card(
            label="Upcoming Tasks",
            value=str(pm_upcoming),
            trend="Next 7 Days",
            state="info"
        )
    with pm_kpi_cols[2]:
        render_kpi_card(
            label="Completed Tasks",
            value=str(pm_completed),
            trend="This Period",
            state="optimal"
        )
    with pm_kpi_cols[3]:
        render_kpi_card(
            label="Overdue Runs",
            value=str(pm_overdue),
            trend="Needs Attention",
            is_positive=pm_overdue == 0,
            state="failure" if pm_overdue > 0 else "optimal"
        )
    with pm_kpi_cols[4]:
        render_kpi_card(
            label="Compliance Rate",
            value=f"{pm_compliance:.1f}%",
            trend="Target limit > 95%",
            is_positive=pm_compliance >= 95.0,
            state="optimal" if pm_compliance >= 95.0 else "warning"
        )

    # Top Intelligence Segment
    intel_cols = st.columns([1, 1])
    with intel_cols[0]:
        # FHI Card display
        st.markdown(
            f"""
            <div class="kpi-container kpi-indicator-{fhi_state}" style="padding: 20px; height: 100%;">
                <div style="font-size: 11px; font-weight: 700; color: #8C7D70; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px;">Factory Health Index (FHI)</div>
                <div style="display: flex; align-items: baseline; gap: 12px; margin-bottom: 8px;">
                    <span style="font-size: 40px; font-weight: 300; color: #2C3539; line-height: 1;">{fhi_score}</span>
                    <span style="font-size: 14px; font-weight: 700; color: {fhi_color}; letter-spacing: 0.05em;">{fhi_status} {fhi_trend}</span>
                </div>
                <div style="font-size: 13px; color: #60686B; line-height: 1.5;">{fhi_explanation}</div>
            </div>
            """, 
            unsafe_allow_html=True
        )
        
    with intel_cols[1]:
        # Priority Matrix Panel
        st.markdown(
            f"""
            <div class="kpi-container" style="padding: 20px; height: 100%;">
                <div style="font-size: 11px; font-weight: 700; color: #8C7D70; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 12px;">Maintenance Priority Matrix</div>
                <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; margin-bottom: 8px;">
                    <div style="border-bottom: 2px solid #B83E3E; padding-bottom: 4px;">
                        <div style="font-size: 10px; font-weight: 700; color: #B83E3E;">HIGH PRIO</div>
                        <div style="font-size: 20px; font-weight: 400; color: #2C3539;">{high_prio_count}</div>
                    </div>
                    <div style="border-bottom: 2px solid #D47A2A; padding-bottom: 4px;">
                        <div style="font-size: 10px; font-weight: 700; color: #D47A2A;">MED PRIO</div>
                        <div style="font-size: 20px; font-weight: 400; color: #2C3539;">{med_prio_count}</div>
                    </div>
                    <div style="border-bottom: 2px solid #1C7A54; padding-bottom: 4px;">
                        <div style="font-size: 10px; font-weight: 700; color: #1C7A54;">LOW PRIO</div>
                        <div style="font-size: 20px; font-weight: 400; color: #2C3539;">{low_prio_count}</div>
                    </div>
                </div>
                <div style="font-size: 12px; color: #60686B; line-height: 1.5; margin-top: 4px;">
                    <strong>Action:</strong> Inspect {high_prio_count} assets immediately. Schedule tool replacements on {med_prio_count} warnings before line failures occur.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    render_divider()

    # 5. Visual Analytics Row
    st.markdown("<h3 style='font-size: 16px; font-weight: 600; color: #2C3539; margin-bottom: 16px;'>Fleet Anomaly & Visual Distribution Matrices</h3>", unsafe_allow_html=True)
    
    chart_cols1 = st.columns(2)
    
    # 1. Machine Failure Distribution
    with chart_cols1[0]:
        st.markdown("<h4 style='font-size: 14px; font-weight: 600; color: #2C3539; margin-bottom: 8px;'>Machine Failure Mode Incidents</h4>", unsafe_allow_html=True)
        failure_sums = df_filtered[['twf', 'hdf', 'pwf', 'osf', 'rnf']].sum()
        fail_labels = ['Tool Wear (TWF)', 'Heat Dissipation (HDF)', 'Power Failure (PWF)', 'Overstrain (OSF)', 'Random (RNF)']
        fail_counts = failure_sums.values
        total_failures_sum = fail_counts.sum()
        
        fail_pct = [f"{(count / total_failures_sum * 100):.1f}%" if total_failures_sum > 0 else "0.0%" for count in fail_counts]
        
        fig_fail = go.Figure(go.Bar(
            x=fail_labels,
            y=fail_counts,
            text=fail_pct if total_failures_sum > 0 else None,
            textposition='auto',
            marker_color=['#8C7D70', '#B83E3E', '#2C3539', '#D47A2A', '#E5E3DF'],
            hovertemplate="<b>%{x}</b><br>Incidents: %{y}<extra></extra>"
        ))
        
        fig_fail.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font_family='Segoe UI',
            margin=dict(l=20, r=20, t=10, b=10),
            height=280
        )
        fig_fail.update_xaxes(showgrid=False, linecolor='#E5E3DF', tickfont=dict(color='#8C7D70', size=11))
        fig_fail.update_yaxes(title="Incident Count", showgrid=True, gridcolor='#E5E3DF', linecolor='#E5E3DF', tickfont=dict(color='#8C7D70', size=11))
        st.plotly_chart(fig_fail, use_container_width=True, config={'displayModeBar': False})
        
    # 2. Machine Type Distribution
    with chart_cols1[1]:
        st.markdown("<h4 style='font-size: 14px; font-weight: 600; color: #2C3539; margin-bottom: 8px;'>Asset Quality Class Allocation</h4>", unsafe_allow_html=True)
        type_counts = df_filtered['type_desc'].value_counts()
        
        fig_type = go.Figure(go.Pie(
            labels=type_counts.index,
            values=type_counts.values,
            hole=0.65,
            marker_colors=['#2C3539', '#8C7D70', '#E5E3DF'],
            textinfo='percent',
            hovertemplate="<b>%{label}</b><br>Assets: %{value:,}<br>Ratio: %{percent}<extra></extra>"
        ))
        
        fig_type.update_layout(
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font_family='Segoe UI',
            margin=dict(l=20, r=20, t=10, b=10),
            height=280,
            showlegend=True,
            legend=dict(orientation="h", y=-0.1, x=0.5, xanchor="center")
        )
        st.plotly_chart(fig_type, use_container_width=True, config={'displayModeBar': False})

    st.markdown("<br>", unsafe_allow_html=True)

    chart_cols2 = st.columns(2)
    
    # 3. RPM Analysis
    with chart_cols2[0]:
        st.markdown("<h4 style='font-size: 14px; font-weight: 600; color: #2C3539; margin-bottom: 8px;'>Rotational Speed (RPM) Distribution Envelope</h4>", unsafe_allow_html=True)
        
        df_normal_rpm = df_filtered[df_filtered['failure'] == 0]['rpm']
        df_failed_rpm = df_filtered[df_filtered['failure'] == 1]['rpm']
        
        fig_rpm = go.Figure()
        fig_rpm.add_trace(go.Histogram(
            x=df_normal_rpm,
            name='Optimal Run',
            marker_color='#1C7A54',
            opacity=0.75,
            hovertemplate="<b>Optimal Run</b><br>RPM Range: %{x}<br>Nodes: %{y}<extra></extra>"
        ))
        if not df_failed_rpm.empty:
            fig_rpm.add_trace(go.Histogram(
                x=df_failed_rpm,
                name='Failure Incident',
                marker_color='#B83E3E',
                opacity=0.75,
                hovertemplate="<b>Failure Incident</b><br>RPM Range: %{x}<br>Nodes: %{y}<extra></extra>"
            ))
            
        fig_rpm.update_layout(
            barmode='overlay',
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font_family='Segoe UI',
            margin=dict(l=20, r=20, t=10, b=10),
            height=280,
            showlegend=True,
            legend=dict(orientation="h", y=1.05, x=1, xanchor="right")
        )
        fig_rpm.update_xaxes(title="Speed (RPM)", showgrid=True, gridcolor='#E5E3DF', linecolor='#E5E3DF', tickfont=dict(color='#8C7D70', size=11))
        fig_rpm.update_yaxes(title="Asset Node Count", showgrid=True, gridcolor='#E5E3DF', linecolor='#E5E3DF', tickfont=dict(color='#8C7D70', size=11))
        st.plotly_chart(fig_rpm, use_container_width=True, config={'displayModeBar': False})
        
    # 4. Tool Wear Analysis
    with chart_cols2[1]:
        st.markdown("<h4 style='font-size: 14px; font-weight: 600; color: #2C3539; margin-bottom: 8px;'>Cumulative Tool Wear & Failure Thresholds</h4>", unsafe_allow_html=True)
        
        df_normal_wear = df_filtered[df_filtered['failure'] == 0]['tool_wear']
        df_failed_wear = df_filtered[df_filtered['failure'] == 1]['tool_wear']
        
        fig_wear = go.Figure()
        fig_wear.add_trace(go.Histogram(
            x=df_normal_wear,
            name='Optimal Run',
            marker_color='#8C7D70',
            opacity=0.75,
            hovertemplate="<b>Optimal Run</b><br>Wear: %{x} min<br>Nodes: %{y}<extra></extra>"
        ))
        if not df_failed_wear.empty:
            fig_wear.add_trace(go.Histogram(
                x=df_failed_wear,
                name='Failure Incident',
                marker_color='#B83E3E',
                opacity=0.75,
                hovertemplate="<b>Failure Incident</b><br>Wear: %{x} min<br>Nodes: %{y}<extra></extra>"
            ))
            
        fig_wear.add_vline(
            x=200.0,
            line_width=1.5,
            line_dash="dash",
            line_color="#B83E3E",
            annotation_text="Critical Limit (200 min)",
            annotation_position="top left",
            annotation_font=dict(color="#B83E3E", size=10)
        )
        
        fig_wear.update_layout(
            barmode='overlay',
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font_family='Segoe UI',
            margin=dict(l=20, r=20, t=10, b=10),
            height=280,
            showlegend=True,
            legend=dict(orientation="h", y=1.05, x=1, xanchor="right")
        )
        fig_wear.update_xaxes(title="Wear Time (min)", showgrid=True, gridcolor='#E5E3DF', linecolor='#E5E3DF', tickfont=dict(color='#8C7D70', size=11))
        fig_wear.update_yaxes(title="Asset Node Count", showgrid=True, gridcolor='#E5E3DF', linecolor='#E5E3DF', tickfont=dict(color='#8C7D70', size=11))
        st.plotly_chart(fig_wear, use_container_width=True, config={'displayModeBar': False})

    st.markdown("<br>", unsafe_allow_html=True)

    # 6. Primary Operations Grid (AgGrid Console)
    st.markdown("<h4 style='font-size: 16px; font-weight: 600; color: #2C3539; margin-bottom: 12px;'>Factory Floor Fleet Control Console</h4>", unsafe_allow_html=True)
    
    display_cols = ['product_id', 'type_desc', 'rpm', 'torque', 'tool_wear', 'risk_score', 'status']
    df_grid = df_filtered[display_cols].copy()

    if HAS_AGGRID:
        gb = GridOptionsBuilder.from_dataframe(df_grid)
        gb.configure_default_column(resizable=True, sortable=True, filter=True)
        gb.configure_column("product_id", headerName="Asset ID", pinned="left", width=110)
        gb.configure_column("type_desc", headerName="Class", width=150)
        gb.configure_column("rpm", headerName="RPM", width=100)
        gb.configure_column("torque", headerName="Torque (Nm)", width=120)
        gb.configure_column("tool_wear", headerName="Wear (min)", width=120)
        gb.configure_column("risk_score", headerName="Risk Score (%)", width=130)
        gb.configure_column("status", headerName="Status", width=110)
        
        gb.configure_selection(selection_mode="single", use_checkbox=False)
        grid_options = gb.build()
        
        grid_response = AgGrid(
            df_grid,
            gridOptions=grid_options,
            columns_auto_size_mode=ColumnsAutoSizeMode.FIT_CONTENTS,
            update_mode=GridUpdateMode.SELECTION_CHANGED,
            theme="alpine",
            height=300
        )
        
        selected_rows = grid_response.get("selected_rows", None)
        if selected_rows is not None and len(selected_rows) > 0:
            if isinstance(selected_rows, pd.DataFrame):
                selected_id = selected_rows.iloc[0]["product_id"]
            elif isinstance(selected_rows, list):
                selected_id = selected_rows[0].get("product_id")
            else:
                selected_id = None
                
            if selected_id:
                st.query_params["machine_id"] = selected_id
                st.info(f"Asset selection detected: {selected_id}. Navigate to Machine Explorer to view diagnostics.")
                
    else:
        st.dataframe(
            df_grid.style.background_gradient(cmap="Reds", subset=['risk_score']),
            use_container_width=True,
            height=280
        )
        st.caption("Pro Tip: Click column headers to sort. Double-click to search values.")

    st.markdown("<br>", unsafe_allow_html=True)

    # FEATURE 2: Executive Insight Engine
    # Business logic to dynamically identify highest risk profiles
    risk_by_type = df_filtered.groupby('type_desc')['risk_score'].mean()
    highest_risk_class = risk_by_type.idxmax()
    highest_risk_val = risk_by_type.max()
    
    # Identify primary failure pattern (modal failure)
    failures_sums = df_filtered[['twf', 'hdf', 'pwf', 'osf', 'rnf']].sum()
    top_fail_col = failures_sums.idxmax()
    fail_col_mapping = {
        'twf': 'Tool Wear Degradation (TWF)',
        'hdf': 'Heat Dissipation Faults (HDF)',
        'pwf': 'Power Variance Fluctuations (PWF)',
        'osf': 'Overstrain Load Failures (OSF)',
        'rnf': 'Random Anomalies (RNF)'
    }
    primary_failure_pattern = fail_col_mapping.get(top_fail_col, "Normal Operation")

    # RPM and Tool wear statistics
    high_rpm_outliers = len(df_filtered[df_filtered['rpm'] > 1800])
    high_wear_warnings = len(df_filtered[df_filtered['tool_wear'] >= 180])
    
    # Query work orders status dynamically
    try:
        from src.data import get_work_orders
        df_orders = get_work_orders()
        open_count = len(df_orders[df_orders['status'] == 'Open'])
        in_progress_count = len(df_orders[df_orders['status'] == 'In Progress'])
        work_order_insight = f"**Work Order Backlog**: There are currently **{open_count} open** and **{in_progress_count} in-progress** maintenance tickets in the database. Active dispatch is recommended."
    except Exception:
        work_order_insight = "**Work Order Backlog**: Maintenance database sync active. Check Work Order Console for active schedules."

    # Assemble Dynamic Observations
    insights = [
        f"**Dynamic Fleet Risk Profile**: **{highest_risk_class}** assets demonstrate the highest concentration of instability, with average risk score ratios sitting at **{highest_risk_val:.1f}%**.",
        f"**Incident Root-Cause Focus**: **{primary_failure_pattern}** represents the dominant failure mode active across filtered telemetry sets.",
        f"**Speed-Torque Outliers**: {high_rpm_outliers} assets are operating above 1,800 RPM. These units show a high correlation with secondary Overstrain load hazards.",
        f"**Wear Threshold Alerts**: {high_wear_warnings} units are running above 180 minutes of continuous tool wear. Immediate tool replacements are suggested for these units.",
        work_order_insight
    ]
    render_insight_panel(insights)


    # FEATURE 4: 10-Second Executive Summary Panel
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<h3 style='font-size: 16px; font-weight: 600; color: #2C3539; margin-bottom: 12px;'>10-Second Executive Summary</h3>", unsafe_allow_html=True)
    
    # Determine critical recommendations
    rec_text = "Schedule preventative tool exchanges on Line 1. Keep operating speeds below 1,750 RPM on High class assets to reduce overstrain."
    if total_failures > 0:
        rec_text = f"Immediate field dispatch required: Address {total_failures} active failures. Focus on the {high_prio_count} High Priority assets in the fleet list."

    summary_card_html = f"""
    <div class="insight-panel" style="border-left: 4px solid {fhi_color}; background-color: rgba(246, 245, 242, 0.3);">
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; font-size: 13px; color: #2C3539; margin-bottom: 12px; padding-bottom: 12px; border-bottom: 1px solid #E5E3DF;">
            <div>
                <strong>Factory Health:</strong><br>
                <span style="font-size: 18px; font-weight: 600; color: {fhi_color};">{fhi_score} ({fhi_status})</span>
            </div>
            <div>
                <strong>Active Alarms:</strong><br>
                <span style="font-size: 18px; font-weight: 600; color: {'#B83E3E' if total_failures > 0 else '#1C7A54'};">{total_failures} Incidents</span>
            </div>
        </div>
        <div style="font-size: 12px; color: #60686B; line-height: 1.6;">
            <strong>Maintenance Priority Status:</strong> {high_prio_count} High | {med_prio_count} Medium | {low_prio_count} Low priority assets.<br>
            <strong>Recommended Operational Action:</strong> {rec_text}
        </div>
    </div>
    """
    st.markdown(summary_card_html, unsafe_allow_html=True)

    # 8. Global Page Footer
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown(
        """
        <div style="border-top: 1px solid #E5E3DF; padding-top: 16px; text-align: center; font-size: 11px; color: #8C7D70; font-weight: 500;">
            FactoryLens Operating Console &nbsp;|&nbsp; Enterprise Fleet Level Management &nbsp;|&nbsp; SCADA Server Sync: Nominal
        </div>
        """, 
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    run_dashboard()
