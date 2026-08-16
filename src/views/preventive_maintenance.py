import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
import sqlite3

from src.data import (
    load_data,
    get_pm_schedules,
    create_pm_schedule,
    update_pm_schedule,
    delete_pm_schedule,
    get_pm_history,
    create_work_order,
    fetch_preventive_recommendations,
    update_pm_schedule_status,
    complete_pm_schedule_task
)
from src.components import render_page_title, render_kpi_card, render_divider, render_empty_state, get_status_badge_html

# Default Technician profiles
TECHNICIAN_DB = {
    "Sarah Jenkins": {"dept": "Machining", "contact": "+1-555-0144", "resp": "Spindle & Feed Drive Specialist"},
    "David Miller": {"dept": "Electrical", "contact": "+1-555-0189", "resp": "SCADA & Calibration Engineer"},
    "Alex Rivera": {"dept": "Machining", "contact": "+1-555-0122", "resp": "Mechanical Integrity Inspector"},
    "John Doe": {"dept": "Machining", "contact": "+1-555-0115", "resp": "Tooling & Wear Analyst"},
    "Jane Doe": {"dept": "Facilities", "contact": "+1-555-0176", "resp": "General Maintenance Specialist"}
}

def run_preventive_maintenance():
    """
    Renders Module 7: Preventive Maintenance Management Console.
    Fully integrated with schedules CRUD, calendar, checklists, history, and AI briefs.
    """
    st.session_state["active_page_title"] = "Preventive Maintenance"
    render_page_title(title="Preventive Maintenance", category="ASSET RELIABILITY CONTROL")

    # Load assets registry for Product ID selector dropdown
    try:
        df_assets = load_data()
    except Exception as e:
        st.error(f"Asset Registry Connection Interrupted: {e}")
        return

    today_str = datetime.now().strftime("%Y-%m-%d")

    # Automatically sweep database to mark schedules as 'Overdue' if next_date < today
    try:
        conn = sqlite3.connect("maintenance_work_orders.db")
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE preventive_schedules
            SET status = 'Overdue'
            WHERE next_date < ? AND status NOT IN ('Completed', 'In Progress', 'Overdue')
        """, (today_str,))
        # Also mark today's items as Scheduled/Upcoming if overdue was completed
        conn.commit()
        conn.close()
    except Exception:
        pass

    # Fetch PM Schedules DataFrame
    df_sched = get_pm_schedules()

    # ==================== FEATURE 10: NOTIFICATIONS ====================
    due_today_count = len(df_sched[(df_sched['next_date'] == today_str) & (df_sched['status'] != 'Completed')])
    overdue_count = len(df_sched[(df_sched['next_date'] < today_str) & (df_sched['status'] != 'Completed')])
    critical_count = len(df_sched[(df_sched['priority'] == 'Critical') & (df_sched['status'] != 'Completed')])

    if due_today_count > 0 or overdue_count > 0 or critical_count > 0:
        notif_html = '<div style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 8px; padding: 14px 16px; margin-bottom: 20px;">'
        notif_html += '<span style="font-size: 11px; font-weight: 700; color: #8C7D70; text-transform: uppercase; letter-spacing: 0.08em; display: block; margin-bottom: 8px;">⚠️ Active Alerts</span>'
        
        badges = []
        if overdue_count > 0:
            badges.append(f'<span class="badge badge-failure" style="margin-right: 8px; margin-bottom: 6px;">{overdue_count} OVERDUE MAINTENANCE TASKS</span>')
        if due_today_count > 0:
            badges.append(f'<span class="badge badge-warning" style="margin-right: 8px; margin-bottom: 6px;">{due_today_count} TASKS DUE TODAY</span>')
        if critical_count > 0:
            badges.append(f'<span class="badge badge-failure" style="margin-right: 8px; margin-bottom: 6px;">{critical_count} CRITICAL PRIORITY ASSIGNMENTS</span>')
            
        notif_html += " ".join(badges) + "</div>"
        st.markdown(notif_html, unsafe_allow_html=True)

    # ==================== FEATURE 6 & 8: STATUS TRACKING AND KPIs ====================
    total_count = len(df_sched)
    upcoming_count = len(df_sched[(df_sched['next_date'] > today_str) & (df_sched['status'].isin(['Scheduled', 'Upcoming']))])
    in_progress_count = len(df_sched[df_sched['status'] == 'In Progress'])
    completed_count = len(df_sched[df_sched['status'] == 'Completed'])
    overdue_kpi = len(df_sched[df_sched['status'] == 'Overdue'])
    
    compliance = 100.0
    if (completed_count + overdue_kpi) > 0:
        compliance = (completed_count / (completed_count + overdue_kpi)) * 100.0

    kpi_cols = st.columns(5)
    with kpi_cols[0]:
        render_kpi_card("Total Scheduled", str(total_count), "Interval Tasks", state="optimal")
    with kpi_cols[1]:
        render_kpi_card("Upcoming", str(upcoming_count), "Next 7 Days", state="optimal" if upcoming_count == 0 else "info")
    with kpi_cols[2]:
        render_kpi_card("In Progress", str(in_progress_count), "Active Dispatches", state="warning" if in_progress_count > 0 else "optimal")
    with kpi_cols[3]:
        render_kpi_card("Overdue", str(overdue_kpi), "Immediate Action Needed", is_positive=overdue_kpi == 0, state="failure" if overdue_kpi > 0 else "optimal")
    with kpi_cols[4]:
        render_kpi_card("Compliance Rate", f"{compliance:.1f}%", "Target: >95.0%", is_positive=compliance >= 95.0, state="optimal" if compliance >= 95.0 else "warning")

    render_divider()

    # ==================== FEATURE 9 & 10: SEARCH, FILTERS & SORTING ====================
    st.markdown("<h3 style='font-size: 14px; font-weight: 700; color: #2C3539; margin-bottom: 12px; text-transform: uppercase;'>Filter Panel</h3>", unsafe_allow_html=True)
    
    filter_cols = st.columns(4)
    with filter_cols[0]:
        filter_tech = st.selectbox("Technician", options=["All"] + list(TECHNICIAN_DB.keys()))
    with filter_cols[1]:
        filter_freq = st.selectbox("Frequency", options=["All", "Daily", "Weekly", "Monthly", "Quarterly", "Yearly"])
    with filter_cols[2]:
        filter_status = st.selectbox("Status", options=["All", "Scheduled", "Upcoming", "In Progress", "Completed", "Overdue"])
    with filter_cols[3]:
        filter_sort = st.selectbox("Sort By", options=["Due Date (Ascending)", "Due Date (Descending)", "Priority (Highest)", "Technician"])

    # Apply filters
    filtered_df = df_sched.copy()
    if filter_tech != "All":
        filtered_df = filtered_df[filtered_df['technician'] == filter_tech]
    if filter_freq != "All":
        filtered_df = filtered_df[filtered_df['frequency'] == filter_freq]
    if filter_status != "All":
        filtered_df = filtered_df[filtered_df['status'] == filter_status]

    # Sorting
    if "Due Date (Ascending)" in filter_sort:
        filtered_df = filtered_df.sort_values(by="next_date", ascending=True)
    elif "Due Date (Descending)" in filter_sort:
        filtered_df = filtered_df.sort_values(by="next_date", ascending=False)
    elif "Priority (Highest)" in filter_sort:
        priority_weights = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}
        filtered_df["prio_weight"] = filtered_df["priority"].map(priority_weights)
        filtered_df = filtered_df.sort_values(by="prio_weight", ascending=False).drop(columns=["prio_weight"])
    elif "Technician" in filter_sort:
        filtered_df = filtered_df.sort_values(by="technician", ascending=True)

    # Tabs for Calendar, Schedule List/CRUD, History
    tab_calendar, tab_schedule, tab_history = st.tabs([
        "📅 Maintenance Calendar & Timeline",
        "⚙️ Preventive Schedules Manager",
        "📋 Maintenance Completion Logs"
    ])

    # ==================== FEATURE 2: MAINTENANCE CALENDAR ====================
    with tab_calendar:
        st.markdown("<h4 style='font-size: 15px; font-weight: 700; color: #2C3539; margin-bottom: 12px;'>Timeline Inspector</h4>", unsafe_allow_html=True)
        
        cal_today = filtered_df[filtered_df['next_date'] == today_str]
        cal_upcoming = filtered_df[filtered_df['next_date'] > today_str]
        cal_overdue = filtered_df[filtered_df['next_date'] < today_str]

        col_overdue_list, col_today_list, col_upcoming_list = st.columns(3)
        
        with col_overdue_list:
            st.markdown(
                "<div style='background-color: rgba(184, 62, 62, 0.04); border: 1px solid rgba(184, 62, 62, 0.16); padding: 12px; border-radius: 6px; height: 100%;'>"
                "<h5 style='color:#B83E3E; margin-top:0; font-size:12px; font-weight:700; text-transform:uppercase;'>Overdue Inspections</h5>",
                unsafe_allow_html=True
            )
            if cal_overdue.empty:
                render_empty_state("No Overdue Inspections", "All historical schedules are up to date.")
            else:
                for _, row in cal_overdue.iterrows():
                    tech_name = row['technician']
                    tech_info = TECHNICIAN_DB.get(tech_name, {"contact": "N/A"})
                    st.markdown(
                        f"""
                        <div style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 6px; padding: 10px; margin-bottom: 8px; font-size:12px; line-height:1.5;">
                            <strong>Asset ID:</strong> {row['machine_id']} <br>
                            <strong>Category:</strong> {row['category']} <br>
                            <strong>Technician:</strong> {tech_name} ({tech_info['contact']}) <br>
                            <strong>Next Date:</strong> <span style="color:#B83E3E; font-weight:600;">{row['next_date']}</span> <br>
                            <strong>Priority:</strong> {row['priority']}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
            st.markdown("</div>", unsafe_allow_html=True)

        with col_today_list:
            st.markdown(
                "<div style='background-color: rgba(212, 122, 42, 0.04); border: 1px solid rgba(212, 122, 42, 0.16); padding: 12px; border-radius: 6px; height: 100%;'>"
                "<h5 style='color:#D47A2A; margin-top:0; font-size:12px; font-weight:700; text-transform:uppercase;'>Due Today</h5>",
                unsafe_allow_html=True
            )
            if cal_today.empty:
                render_empty_state("No Inspections Today", "No maintenance runs scheduled for today's shifts.")
            else:
                for _, row in cal_today.iterrows():
                    tech_name = row['technician']
                    tech_info = TECHNICIAN_DB.get(tech_name, {"contact": "N/A"})
                    st.markdown(
                        f"""
                        <div style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 6px; padding: 10px; margin-bottom: 8px; font-size:12px; line-height:1.5;">
                            <strong>Asset ID:</strong> {row['machine_id']} <br>
                            <strong>Category:</strong> {row['category']} <br>
                            <strong>Technician:</strong> {tech_name} ({tech_info['contact']}) <br>
                            <strong>Next Date:</strong> <span style="color:#D47A2A; font-weight:600;">{row['next_date']}</span> <br>
                            <strong>Priority:</strong> {row['priority']}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
            st.markdown("</div>", unsafe_allow_html=True)

        with col_upcoming_list:
            st.markdown(
                "<div style='background-color: rgba(28, 122, 84, 0.04); border: 1px solid rgba(28, 122, 84, 0.16); padding: 12px; border-radius: 6px; height: 100%;'>"
                "<h5 style='color:#1C7A54; margin-top:0; font-size:12px; font-weight:700; text-transform:uppercase;'>Upcoming Inspections</h5>",
                unsafe_allow_html=True
            )
            if cal_upcoming.empty:
                render_empty_state("No Upcoming Inspections", "No pending future intervals.")
            else:
                for _, row in cal_upcoming.iterrows():
                    tech_name = row['technician']
                    tech_info = TECHNICIAN_DB.get(tech_name, {"contact": "N/A"})
                    st.markdown(
                        f"""
                        <div style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 6px; padding: 10px; margin-bottom: 8px; font-size:12px; line-height:1.5;">
                            <strong>Asset ID:</strong> {row['machine_id']} <br>
                            <strong>Category:</strong> {row['category']} <br>
                            <strong>Technician:</strong> {tech_name} ({tech_info['contact']}) <br>
                            <strong>Next Date:</strong> <span style="color:#1C7A54; font-weight:600;">{row['next_date']}</span> <br>
                            <strong>Priority:</strong> {row['priority']}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
            st.markdown("</div>", unsafe_allow_html=True)

    # ==================== FEATURE 1, 3, 4, 5, 6, 8: SCHEDULE CRUD & CHECKLIST & WORK ORDERS ====================
    with tab_schedule:
        st.markdown("<h4 style='font-size: 15px; font-weight: 700; color: #2C3539; margin-bottom: 12px;'>Preventive Maintenance Registry</h4>", unsafe_allow_html=True)

        # 1. Main Grid Table View
        if filtered_df.empty:
            render_empty_state("No Schedules Found", "Try adjusting the filters above.")
        else:
            display_cols = ['id', 'machine_id', 'machine_type', 'category', 'frequency', 'technician', 'next_date', 'priority', 'status']
            df_display = filtered_df[display_cols].copy()
            df_display.columns = ['ID', 'Asset ID', 'Machine Quality', 'Category (Type)', 'Frequency', 'Technician', 'Next Date', 'Priority', 'Status']
            
            st.dataframe(df_display, use_container_width=True, hide_index=True)

            # Master-Detail Inspector
            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
            schedule_options = {f"ID #{row['id']} - {row['machine_id']} ({row['category']})": row['id'] for _, row in filtered_df.iterrows()}
            selected_lbl = st.selectbox("Select Scheduled Task to Inspect & Manage:", options=list(schedule_options.keys()))
            selected_id = schedule_options[selected_lbl]

            selected_row = filtered_df[filtered_df['id'] == selected_id].iloc[0]
            tech_name = selected_row['technician']
            tech_info = TECHNICIAN_DB.get(tech_name, {"dept": "N/A", "contact": "N/A", "resp": "N/A"})

            # Details & Actions Panel
            detail_col, action_col = st.columns([3, 2])

            with detail_col:
                st.markdown(
                    f"""
                    <div style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(44,53,57,0.03);">
                        <h4 style="margin-top: 0; color: #2C3539; font-size: 16px; font-weight: 700;">Task ID #{selected_row['id']} Details</h4>
                        <hr style="margin: 12px 0; border-color: #E5E3DF;">
                        <table style="width: 100%; border-collapse: collapse; font-size: 13px; color: #60686B; line-height: 1.6;">
                            <tr><td style="width: 40%; font-weight: 600; padding: 4px 0;">Asset ID:</td><td>{selected_row['machine_id']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Machine Quality Class:</td><td>{selected_row['machine_type']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Maintenance Category:</td><td>{selected_row['category']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Frequency Check:</td><td>{selected_row['frequency']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Assigned Technician:</td><td>{tech_name}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Technician Department:</td><td>{tech_info['dept']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Technician Contact:</td><td>{tech_info['contact']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Technician Responsibility:</td><td>{tech_info['resp']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Next Maintenance Date:</td><td>{selected_row['next_date']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Estimated Duration:</td><td>{selected_row['duration']} minutes</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Priority:</td><td>{selected_row['priority']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Status:</td><td>{get_status_badge_html(selected_row['status'])}</td></tr>
                        </table>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                # ==================== FEATURE 5: MAINTENANCE CHECKLIST ====================
                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
                st.markdown("<span style='font-size: 13px; font-weight: 700; color: #2C3539; text-transform: uppercase;'>Inspection Checklist</span>", unsafe_allow_html=True)
                
                checklist_items = [x.strip() for x in selected_row['checklist'].split(",") if x.strip()]
                checklist_states = [x.strip() for x in selected_row['checklist_states'].split(",") if x.strip()]
                
                # Align lengths
                if len(checklist_states) < len(checklist_items):
                    checklist_states += ["0"] * (len(checklist_items) - len(checklist_states))
                
                checklist_updated = False
                new_states = []
                
                for idx, item in enumerate(checklist_items):
                    is_checked = (checklist_states[idx] == "1")
                    checked = st.checkbox(item, value=is_checked, key=f"chk_{selected_id}_{idx}")
                    new_states.append("1" if checked else "0")
                    if checked != is_checked:
                        checklist_updated = True
                        
                if checklist_updated:
                    states_str = ",".join(new_states)
                    update_pm_schedule(
                        schedule_id=selected_id,
                        machine_id=selected_row['machine_id'],
                        machine_type=selected_row['machine_type'],
                        category=selected_row['category'],
                        frequency=selected_row['frequency'],
                        technician=selected_row['technician'],
                        department=selected_row['department'],
                        contact=selected_row['contact'],
                        next_date=selected_row['next_date'],
                        duration=selected_row['duration'],
                        priority=selected_row['priority'],
                        status=selected_row['status'],
                        checklist=selected_row['checklist'],
                        checklist_states=states_str
                    )
                    st.rerun()

            with action_col:
                st.markdown(
                    """
                    <div style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(44,53,57,0.03); height: 100%;">
                        <h4 style="margin-top: 0; color: #2C3539; font-size: 14px; font-weight: 700; text-transform: uppercase; letter-spacing:0.05em;">Console Operations</h4>
                        <hr style="margin: 12px 0; border-color: #E5E3DF;">
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                # ==================== FEATURE 6: GENERATE WORK ORDER ====================
                st.markdown("<span style='font-size: 12px; font-weight: 700; color: #8C7D70; text-transform: uppercase;'>1. Dispatch Work Order</span>", unsafe_allow_html=True)
                if selected_row['status'] == 'In Progress':
                    st.info("⚠️ This task is currently dispatching. Complete the work order in the registry to reset standard intervals.")
                else:
                    gen_wo = st.button("🔧 Generate Work Order", use_container_width=True, type="primary", key=f"btn_wo_{selected_id}")
                    if gen_wo:
                        # Automatically create standard work order record
                        desc = f"Preventive Maintenance dispatch checklist: {selected_row['checklist']}."
                        created_id = create_work_order(
                            product_id=selected_row['machine_id'],
                            issue_type=selected_row['category'],
                            priority=selected_row['priority'],
                            assignee=selected_row['technician'],
                            status="Open",
                            description=desc,
                            target_date=selected_row['next_date'],
                            schedule_id=selected_id
                        )
                        if created_id:
                            # Update schedule status to In Progress
                            update_pm_schedule_status(selected_id, "In Progress")
                            st.session_state["prefilled_work_order"] = {
                                "product_id": selected_row['machine_id'],
                                "machine_type": selected_row['machine_type'],
                                "quality_class": selected_row['machine_type'].split(" ")[-1].replace("(", "").replace(")", ""),
                                "issue_type": selected_row['category'],
                                "health_status": "Scheduled Run",
                                "risk_level": "PREVENTIVE",
                                "priority": selected_row['priority'],
                                "rec_action": "Standard checklist procedure inspection.",
                                "ai_recommendation": ""
                            }
                            st.success(f"Work Order #{created_id} created successfully!")
                            st.switch_page("src/views/work_orders.py")
                        else:
                            st.error("Failed to compile work order.")

                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

                # ==================== FEATURE 8: AI ASSISTANT RECOMMENDATIONS ====================
                st.markdown("<span style='font-size: 12px; font-weight: 700; color: #8C7D70; text-transform: uppercase;'>2. Local LLM Assistant Brief</span>", unsafe_allow_html=True)
                ai_btn = st.button("🤖 Generate AI Recommendations", use_container_width=True, key=f"btn_ai_{selected_id}")
                if ai_btn:
                    with st.spinner("Compiling technical brief..."):
                        brief = fetch_preventive_recommendations(selected_row)
                        st.markdown(brief)

                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

                # ==================== FEATURE 4: STATUS TRACKING (Change Status) ====================
                st.markdown("<span style='font-size: 12px; font-weight: 700; color: #8C7D70; text-transform: uppercase;'>3. Update Task Status</span>", unsafe_allow_html=True)
                with st.form(key=f"status_form_{selected_id}"):
                    status_opts = ["Scheduled", "Upcoming", "In Progress", "Completed", "Overdue"]
                    curr_status_idx = status_opts.index(selected_row['status']) if selected_row['status'] in status_opts else 0
                    new_status = st.selectbox("Change Status", options=status_opts, index=curr_status_idx)
                    save_status = st.form_submit_button("Save Status", use_container_width=True)
                    
                if save_status:
                    if new_status == 'Completed':
                        # Transition automatically log to history and shift target next date
                        complete_pm_schedule_task(selected_id, notes="Manually marked as completed from console.")
                        st.success("Inspections completed and schedule interval updated.")
                        st.rerun()
                    else:
                        update_pm_schedule_status(selected_id, new_status)
                        st.success("Status updated.")
                        st.rerun()

                # ==================== FEATURE 1: EDIT / DELETE CRUD SCHEDULES ====================
                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
                st.markdown("<span style='font-size: 12px; font-weight: 700; color: #8C7D70; text-transform: uppercase;'>4. Remove Schedule</span>", unsafe_allow_html=True)
                confirm_del = st.checkbox("Authorized purging deletion", key=f"del_chk_{selected_id}")
                del_btn = st.button("🗑️ Delete Schedule", use_container_width=True, disabled=not confirm_del, key=f"del_btn_{selected_id}")
                if del_btn and confirm_del:
                    if delete_pm_schedule(selected_id):
                        st.success("Schedule deleted.")
                        st.rerun()

        # RENDER ADD SCHEDULE FORM
        st.markdown("<hr style='margin: 20px 0; border-color:#E5E3DF;'>", unsafe_allow_html=True)
        st.markdown("<h4 style='font-size: 15px; font-weight: 700; color: #2C3539; margin-bottom: 12px;'>Create Scheduled Maintenance Run</h4>", unsafe_allow_html=True)
        
        with st.form(key="add_schedule_form", clear_on_submit=True):
            col_add1, col_add2 = st.columns(2)
            with col_add1:
                machine_options = sorted(df_assets['product_id'].dropna().unique())
                add_machine = st.selectbox("Target Machine (Asset ID)", options=machine_options)
                
                # Fetch quality class
                match_row = df_assets[df_assets['product_id'] == add_machine].iloc[0]
                add_quality = match_row['type_desc']
                
                add_category = st.selectbox("Category (Maintenance Type)", options=[
                    "Heat Dissipation Failure (HDF)",
                    "Tool Wear Failure (TWF)",
                    "Power Failure (PWF)",
                    "Overstrain Failure (OSF)",
                    "Random Failure (RNF)",
                    "General Maintenance Inspection",
                    "Calibration Check"
                ])
                
                add_frequency = st.selectbox("Frequency", options=["Daily", "Weekly", "Monthly", "Quarterly", "Yearly"])
                add_tech = st.selectbox("Assigned Technician", options=list(TECHNICIAN_DB.keys()))
                
            with col_add2:
                add_date = st.date_input("First Maintenance Run", value=date.today())
                add_duration = st.number_input("Estimated Duration (mins)", min_value=10, max_value=480, value=60, step=5)
                add_priority = st.selectbox("Priority Tier", options=["Low", "Medium", "High", "Critical"])
                
                # Default checklists mapped to categories
                default_checklist_items = {
                    "Heat Dissipation Failure (HDF)": "Check coolant levels,Purge heat sinks,Clean air intake vents,Verify process temperature delta",
                    "Tool Wear Failure (TWF)": "Replace cutting tool bit,Inspect spindle concentricity,Calibrate wear sensor parameters,Run test cycle",
                    "Power Failure (PWF)": "Verify current load parameters,Test wire harness connectivity,Grounding connection inspect,Relay sync verify",
                    "Overstrain Failure (OSF)": "Reduce feed rates check,Inspect spindle axis guide rails,Lubricate carriage rails,Spindle torque verify",
                    "Random Failure (RNF)": "Inspect emergency circuit limits,Verify system SCADA sync,Full mechanical sweep,Grounding circuit check",
                    "General Maintenance Inspection": "Clean chassis housing,Verify spindle concentricity,Lubricate roller bearing points,Inspect feed rails",
                    "Calibration Check": "Verify sensor axis metrics,Test torque alignment,Reset tool wear index,Record speed variance logs"
                }
                
                add_checklist = st.text_area("Checklist (comma-separated tasks)", value=default_checklist_items.get(add_category, "Inspect coolant,Check spindle,Replace worn tool,Lubricate bearings,Safety inspection"))

            submit_add = st.form_submit_button("Register Maintenance Schedule", use_container_width=True)

        if submit_add:
            states_str = ",".join(["0"] * len(add_checklist.split(","))) if add_checklist else ""
            created_id = create_pm_schedule(
                machine_id=add_machine,
                machine_type=add_quality,
                category=add_category,
                frequency=add_frequency,
                technician=add_tech,
                department=TECHNICIAN_DB[add_tech]["dept"],
                contact=TECHNICIAN_DB[add_tech]["contact"],
                next_date=add_date.strftime("%Y-%m-%d"),
                duration=int(add_duration),
                priority=add_priority,
                status="Scheduled",
                checklist=add_checklist,
                checklist_states=states_str
            )
            if created_id:
                st.success("Scheduled Maintenance Run registered successfully!")
                st.rerun()
            else:
                st.error("Failed to commit schedule.")

    # ==================== FEATURE 7: MAINTENANCE HISTORY ====================
    with tab_history:
        st.markdown("<h4 style='font-size: 15px; font-weight: 700; color: #2C3539; margin-bottom: 12px;'>Completed Maintenance Log Sheet</h4>", unsafe_allow_html=True)

        search_query = st.text_input("🔍 Search History by Machine ID, Technician, or notes:", value="")
        
        df_history = get_pm_history()
        
        # Filter history
        if not df_history.empty:
            hist_filtered = df_history.copy()
            if search_query:
                q = search_query.lower()
                hist_filtered = hist_filtered[
                    hist_filtered['machine_id'].str.lower().str.contains(q) |
                    hist_filtered['technician'].str.lower().str.contains(q) |
                    hist_filtered['work_performed'].str.lower().str.contains(q) |
                    hist_filtered['notes'].str.lower().str.contains(q)
                ]
            
            if hist_filtered.empty:
                render_empty_state("No Completed Records Matching Search Query")
            else:
                hist_cols = ['id', 'machine_id', 'maintenance_date', 'technician', 'duration', 'status', 'work_performed', 'notes']
                df_hist_display = hist_filtered[hist_cols].copy()
                df_hist_display.columns = ['ID', 'Asset ID', 'Completion Date', 'Technician', 'Duration (mins)', 'Status', 'Work Summary', 'Inspector Notes']
                st.dataframe(df_hist_display, use_container_width=True, hide_index=True)
        else:
            render_empty_state("No Maintenance Completed Yet", "Log runs or complete work orders to populate history.")
