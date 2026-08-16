import streamlit as st
import pandas as pd
from datetime import datetime, date
from src.data import (
    load_data, 
    get_work_orders, 
    create_work_order, 
    update_work_order_status, 
    delete_work_order
)
import importlib
import src.components
importlib.reload(src.components)
from src.components import render_page_title, render_kpi_card, render_divider, render_empty_state
def get_professional_description(issue_type: str) -> str:
    issue_upper = str(issue_type).upper()
    if "HEAT DISSIPATION" in issue_upper or "HDF" in issue_upper:
        return "Inspect the cooling system, verify coolant circulation, and clean air filters to restore optimal operating temperature."
    elif "TOOL WEAR" in issue_upper or "TWF" in issue_upper:
        return "Replace worn cutting tools, inspect tool alignment, and recalibrate machining parameters before resuming production."
    elif "POWER" in issue_upper or "PWF" in issue_upper:
        return "Inspect the electrical system, power supply, motor connections, and control circuits to identify and resolve the fault."
    elif "OVERSTRAIN" in issue_upper or "OSF" in issue_upper:
        return "Reduce machine load, inspect spindle alignment, and verify operating parameters before restarting the machine."
    elif "RANDOM" in issue_upper or "RNF" in issue_upper:
        return "Perform a complete diagnostic inspection to identify the root cause and carry out the required corrective maintenance."
    else:
        return "Routine preventive maintenance and general machine inspection are recommended to ensure continued reliable operation."


def run_work_orders():
    """
    Renders Modules 5 & 6: Work Order Creation & Management Console.
    Uses SQLite database for persistence.
    """
    st.session_state["active_page_title"] = "Work Order Console"
    # 1. Page Scaffolding
    render_page_title(title="Work Order Console", category="MAINTENANCE OPERATIONS")

    # Initialize / Load datasets
    try:
        df_assets = load_data()
    except Exception as e:
        st.error(f"Asset Registry Connection Interrupted: {e}")
        return

    # Tabs for creation and registry management
    tab_registry, tab_create = st.tabs(["📋 Work Order Registry", "➕ Create Work Order"])

    # ==================== TAB 1: REGISTRY ====================
    with tab_registry:
        df_orders = get_work_orders()

        # Calculate KPIs
        total_orders = len(df_orders)
        open_orders = len(df_orders[df_orders['status'] == 'Open'])
        progress_orders = len(df_orders[df_orders['status'] == 'In Progress'])
        completed_orders = len(df_orders[df_orders['status'] == 'Completed'])

        kpi_cols = st.columns(4)
        with kpi_cols[0]:
            render_kpi_card(
                label="Total Work Orders",
                value=str(total_orders),
                trend=None,
                is_positive=True,
                state="optimal"
            )
        with kpi_cols[1]:
            render_kpi_card(
                label="Open Registry Tasks",
                value=str(open_orders),
                trend=None,
                is_positive=False,
                state="failure" if open_orders > 0 else "optimal"
            )
        with kpi_cols[2]:
            render_kpi_card(
                label="Active Repairs",
                value=str(progress_orders),
                trend=None,
                is_positive=True,
                state="warning" if progress_orders > 0 else "optimal"
            )
        with kpi_cols[3]:
            render_kpi_card(
                label="Completed Repairs",
                value=str(completed_orders),
                trend=None,
                is_positive=True,
                state="optimal"
            )

        render_divider()

        # Search and Filters Panel
        st.markdown("<h4 style='font-size:14px; font-weight: 600; color: #2C3539; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.05em;'>Filter & Search Registry</h4>", unsafe_allow_html=True)
        
        filter_col1, filter_col2, filter_col3 = st.columns([2, 1, 1])
        with filter_col1:
            search_query = st.text_input(
                "Search text:",
                placeholder="Search by Machine ID, Assignee, or Description...",
                label_visibility="collapsed"
            ).strip()
        with filter_col2:
            status_filter = st.selectbox(
                "Filter by Status",
                options=["All Statuses", "Open", "In Progress", "Pending", "Completed"],
                index=0
            )
        with filter_col3:
            priority_filter = st.selectbox(
                "Filter by Priority",
                options=["All Priorities", "Low", "Medium", "High", "Critical"],
                index=0
            )

        # Apply filtering logic
        filtered_df = df_orders.copy()
        
        if search_query:
            filtered_df = filtered_df[
                filtered_df['product_id'].str.contains(search_query, case=False, na=False) |
                filtered_df['assignee'].str.contains(search_query, case=False, na=False) |
                filtered_df['description'].str.contains(search_query, case=False, na=False) |
                filtered_df['issue_type'].str.contains(search_query, case=False, na=False)
            ]
        
        if status_filter != "All Statuses":
            filtered_df = filtered_df[filtered_df['status'] == status_filter]
            
        if priority_filter != "All Priorities":
            filtered_df = filtered_df[filtered_df['priority'] == priority_filter]

        if filtered_df.empty:
            render_empty_state("No Work Orders Found", "Refine search keywords or adjust dropdown filters.", icon_type="search")
        else:
            # Master-Detail Grid Layout
            master_col, detail_col = st.columns([3, 2])
            
            with master_col:
                st.markdown("<h5 style='font-size:12px; font-weight: 700; color: #8C7D70; text-transform: uppercase; margin-bottom: 10px;'>Active Records</h5>", unsafe_allow_html=True)
                
                # Format dataframe for display
                display_df = filtered_df[['id', 'product_id', 'issue_type', 'priority', 'status', 'assignee', 'target_date']].copy()
                display_df.columns = ['ID', 'Asset ID', 'Issue Type', 'Priority', 'Status', 'Assignee', 'Deadline']
                
                # Selectbox selector for detailed management
                order_options = {f"Order #{row['id']} - {row['product_id']} ({row['issue_type'][:20]}...)": row['id'] for _, row in filtered_df.iterrows()}
                selected_label = st.selectbox("Select Work Order to Inspect & Manage:", options=list(order_options.keys()))
                selected_id = order_options[selected_label]
                
                st.dataframe(
                    display_df,
                    use_container_width=True,
                    hide_index=True
                )

            with detail_col:
                selected_row = filtered_df[filtered_df['id'] == selected_id].iloc[0]
                
                # Check for placeholder in the description dynamically at render time
                raw_desc = selected_row['description']
                if raw_desc.strip() in ["hbfksbfw", "", "placeholder", "test", "dummy"] or len(raw_desc.strip()) < 10:
                    clean_desc_detail = get_professional_description(selected_row['issue_type'])
                else:
                    clean_desc_detail = raw_desc

                # Styled Details Panel Container
                st.markdown(
                    f"""
                    <div style="background-color: #FFFFFF; border: 1px solid #E5E3DF; border-radius: 8px; padding: 20px; box-shadow: 0 1px 3px rgba(44,53,57,0.03);">
                        <h4 style="margin-top: 0; color: #2C3539; font-size: 16px; font-weight: 700;">Order #{selected_row['id']} Detail Sheet</h4>
                        <hr style="margin: 12px 0; border-color: #E5E3DF;">
                        <table style="width: 100%; border-collapse: collapse; font-size: 13px; color: #60686B; line-height: 1.6;">
                            <tr><td style="width: 35%; font-weight: 600; padding: 4px 0;">Asset ID:</td><td>{selected_row['product_id']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Issue Category:</td><td>{selected_row['issue_type']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Priority Level:</td><td>{selected_row['priority']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Lead Assignee:</td><td>{selected_row['assignee']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Created Date:</td><td>{selected_row['created_at']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Deadline:</td><td>{selected_row['target_date']}</td></tr>
                            <tr><td style="font-weight: 600; padding: 4px 0;">Current Status:</td><td><strong>{selected_row['status']}</strong></td></tr>
                        </table>
                        <div style="margin-top: 12px; font-size: 13px; color: #60686B;">
                            <strong>Job Description:</strong><br>
                            <span style="font-style: italic; color: #2C3539;">"{clean_desc_detail}"</span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                
                # Inline Management Actions form
                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
                with st.form(key=f"manage_form_{selected_id}"):
                    st.markdown("<span style='font-size: 12px; font-weight: 700; color: #8C7D70; text-transform: uppercase;'>Update Work Order Status</span>", unsafe_allow_html=True)
                    status_options = ["Open", "In Progress", "Pending", "Completed"]
                    current_idx = status_options.index(selected_row['status']) if selected_row['status'] in status_options else 0
                    
                    new_status = st.selectbox(
                        "Change Status",
                        options=status_options,
                        index=current_idx,
                        label_visibility="collapsed"
                    )
                    
                    save_btn = st.form_submit_button("Save Status Changes", use_container_width=True)
                    
                if save_btn:
                    if update_work_order_status(selected_id, new_status):
                        # Hook to update associated preventive schedule status
                        if 'schedule_id' in selected_row and pd.notna(selected_row['schedule_id']):
                            sched_id = int(selected_row['schedule_id'])
                            if new_status == 'Completed':
                                from src.data import complete_pm_schedule_task
                                complete_pm_schedule_task(sched_id, notes="Work order completed via console.", work_performed=selected_row['description'])
                            elif new_status == 'In Progress':
                                from src.data import update_pm_schedule_status
                                update_pm_schedule_status(sched_id, 'In Progress')
                        
                        st.success(f"Work Order #{selected_id} status updated to {new_status} successfully!")
                        st.rerun()
                    else:
                        st.error("Failed to update status record.")


                # Delete Block
                st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
                confirm_delete = st.checkbox("Confirm deletion authorization", key=f"confirm_del_{selected_id}")
                delete_btn = st.button("🗑️ Delete Work Order", use_container_width=True, type="secondary", disabled=not confirm_delete)
                
                if delete_btn and confirm_delete:
                    if delete_work_order(selected_id):
                        st.success(f"Work Order #{selected_id} purged from registry.")
                        st.rerun()
                    else:
                        st.error("Failed to delete record.")

                # Always visible PDF Download block for the selected registry order
                st.markdown("<hr style='margin: 16px 0; border-color: #E5E3DF;'>", unsafe_allow_html=True)
                try:
                    from src.pdf_generator import PDFGenerator
                    pdf_gen = PDFGenerator()
                    
                    ai_cache_key = f"diag_{selected_row['product_id']}"
                    ai_rec = st.session_state.get(ai_cache_key, "")
                    
                    scada_match = df_assets[df_assets['product_id'] == selected_row['product_id']]
                    scada_dict = scada_match.iloc[0].to_dict() if not scada_match.empty else None
                    
                    selected_order_dict = {
                        "id": selected_row['id'],
                        "product_id": selected_row['product_id'],
                        "issue_type": selected_row['issue_type'],
                        "priority": selected_row['priority'],
                        "assignee": selected_row['assignee'],
                        "status": selected_row['status'],
                        "description": selected_row['description'],
                        "created_at": selected_row['created_at'],
                        "target_date": selected_row['target_date']
                    }
                    
                    pdf_data = pdf_gen.build_pdf_report(
                        order_data=selected_order_dict,
                        scada_data=scada_dict,
                        ai_recommendations=ai_rec
                    )
                    
                    st.download_button(
                        label=f"📥 Download Work Order #{selected_row['id']} (PDF)",
                        data=pdf_data,
                        file_name=f"WorkOrder_{selected_row['id']}.pdf",
                        mime="application/pdf",
                        key=f"dl_registry_{selected_row['id']}",
                        use_container_width=True
                    )
                except Exception as pdf_err:
                    st.warning(f"Failed to generate PDF: {pdf_err}")


    # ==================== TAB 2: CREATION ====================
    with tab_create:
        st.markdown("<h4 style='font-size:14px; font-weight: 600; color: #2C3539; margin-bottom: 16px; text-transform: uppercase; letter-spacing: 0.05em;'>Generate New Maintenance Ticket</h4>", unsafe_allow_html=True)
        
        # Check if we just created a work order
        has_created = "last_created_work_order" in st.session_state
        if has_created:
            last_order = st.session_state["last_created_work_order"]
            st.success(f"🎉 **Success**: Maintenance work order **#{last_order['id']}** registered for asset **{last_order['product_id']}**!")
            
            if st.button("➕ Create Another Work Order", use_container_width=True):
                del st.session_state["last_created_work_order"]
                st.rerun()
        else:
            # Check if we have prefilled parameters in session state
            prefill = st.session_state.get("prefilled_work_order", {})
            if prefill:
                st.info(f"ℹ️ **Prefill Data Loaded**: Telemetry anomalies for asset **{prefill.get('product_id')}** have been loaded. Please complete the assignee name and submit.")
                
                # Display Read-only metadata container
                st.markdown(
                    f"""
                    <div style="background-color: #F6F5F2; border: 1px solid #E5E3DF; border-radius: 6px; padding: 12px 16px; margin-bottom: 16px; font-size: 13px; color: #2C3539; line-height: 1.6;">
                        <strong>Telemetry Profile:</strong><br>
                        • <strong>Product ID:</strong> {prefill.get('product_id')}<br>
                        • <strong>Machine Type:</strong> {prefill.get('machine_type')}<br>
                        • <strong>Quality Class:</strong> {prefill.get('quality_class')}<br>
                        • <strong>Failure Type:</strong> {prefill.get('issue_type')}<br>
                        • <strong>Health Status:</strong> {prefill.get('health_status')}<br>
                        • <strong>Risk Level:</strong> {prefill.get('risk_level')}<br>
                        • <strong>Priority:</strong> {prefill.get('priority')}<br>
                        • <strong>Recommended Action:</strong> {prefill.get('rec_action')}
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                
                # Action button to discard prefill
                if st.button("❌ Discard Prefill Request"):
                    del st.session_state["prefilled_work_order"]
                    st.rerun()
                    
            # Container for ticket creation (to support dynamic reactivity on change of widgets)
            with st.container():
                # Dynamic Asset Selector from Dataset
                asset_options = sorted(df_assets['product_id'].dropna().unique())
                
                default_prod = prefill.get("product_id")
                prod_idx = asset_options.index(default_prod) if default_prod in asset_options else 0
                
                form_col1, form_col2 = st.columns(2)
                with form_col1:
                    form_product_id = st.selectbox(
                        "Target Machine (Asset ID)",
                        options=asset_options,
                        index=prod_idx,
                        key="wo_create_product_id",
                        help="Select the hardware serial needing service."
                    )
                    
                    # Load SCADA properties for the selected machine
                    selected_scada = df_assets[df_assets['product_id'] == form_product_id]
                    scada_row = selected_scada.iloc[0] if not selected_scada.empty else None
                    
                    has_scada_fail = False
                    scada_issue = "General Maintenance Inspection"
                    if scada_row is not None:
                        if scada_row.get('machine_failure', 0) == 1 or scada_row.get('failure', 0) == 1:
                            has_scada_fail = True
                            if scada_row.get('twf', 0) == 1:
                                scada_issue = "Tool Wear Failure (TWF)"
                            elif scada_row.get('hdf', 0) == 1:
                                scada_issue = "Heat Dissipation Failure (HDF)"
                            elif scada_row.get('pwf', 0) == 1:
                                scada_issue = "Power Failure (PWF)"
                            elif scada_row.get('osf', 0) == 1:
                                scada_issue = "Overstrain Failure (OSF)"
                            elif scada_row.get('rnf', 0) == 1:
                                scada_issue = "Random Failure (RNF)"
                            else:
                                scada_issue = "Calibration Check"
                        elif scada_row.get('tool_wear', 0) >= 180:
                            scada_issue = "Tool Wear Failure (TWF)"
                        elif (scada_row.get('process_temp', 0) - scada_row.get('air_temp', 0)) >= 8.0:
                            scada_issue = "Heat Dissipation Failure (HDF)"
                        elif scada_row.get('torque', 0) >= 50.0:
                            scada_issue = "Overstrain Failure (OSF)"
                    
                    issue_options = [
                        "Heat Dissipation Failure (HDF)",
                        "Tool Wear Failure (TWF)",
                        "Power Failure (PWF)",
                        "Overstrain Failure (OSF)",
                        "Random Failure (RNF)",
                        "General Maintenance Inspection",
                        "Calibration Check"
                    ]
                    
                    # Determine target default issue
                    default_issue = prefill.get("issue_type") if prefill else scada_issue
                    issue_idx = 0
                    for idx, opt in enumerate(issue_options):
                        if default_issue and default_issue.split(" ")[0].lower() in opt.lower():
                            issue_idx = idx
                            break
                            
                    form_issue_type = st.selectbox(
                        "Service Classification (Issue Type)",
                        options=issue_options,
                        index=issue_idx,
                        key="wo_create_issue_type"
                    )
                    
                    priority_options = ["Low", "Medium", "High", "Critical"]
                    if prefill:
                        default_prio = prefill.get("priority")
                    else:
                        default_prio = "Critical" if has_scada_fail else ("High" if scada_row is not None and scada_row.get('health_score', 100) < 50 else ("Medium" if scada_row is not None and scada_row.get('health_score', 100) < 70 else "Low"))
                        
                    prio_idx = priority_options.index(default_prio) if default_prio in priority_options else 1
                    
                    form_priority = st.selectbox(
                        "Service Priority",
                        options=priority_options,
                        index=prio_idx,
                        key="wo_create_priority"
                    )
                
                with form_col2:
                    form_assignee = st.text_input(
                        "Lead Maintenance Engineer",
                        placeholder="Enter full name of technician",
                        key="wo_create_assignee"
                    )
                    form_target_date = st.date_input(
                        "Target Completion Date",
                        value=date.today(),
                        key="wo_create_target_date"
                    )
                    form_status = st.selectbox(
                        "Initial Ticket Status",
                        options=["Open", "In Progress", "Pending"],
                        key="wo_create_status"
                    )

                # Dynamically generate the professional description based on the currently selected issue type
                clean_description = get_professional_description(form_issue_type)
                
                # Fetch AI diagnostics recommendations if they exist in cache
                ai_cache_key = f"diag_{form_product_id}"
                ai_rec = st.session_state.get(ai_cache_key, "")
                if not ai_rec and prefill:
                    ai_rec = prefill.get("ai_recommendation", "")
                    
                if ai_rec:
                    clean_description += f"\n\nAI Diagnostic Recommendations:\n{ai_rec}"

                form_description = st.text_area(
                    "Maintenance Job Description & Directives",
                    value=clean_description,
                    key="wo_create_description",
                    placeholder="Outline specific fault symptoms, required tools/LOTO precautions, or component replacement details..."
                )

                submit_ticket = st.button("Register Maintenance Work Order", use_container_width=True, type="primary")

            if submit_ticket:
                # Basic validation checks
                if not form_assignee.strip():
                    st.error("Validation error: Please input a Lead Maintenance Engineer name.")
                elif not form_description.strip():
                    st.error("Validation error: Please provide a job description detailing the work scope.")
                else:
                    formatted_date = form_target_date.strftime("%Y-%m-%d")
                    success_id = create_work_order(
                        product_id=form_product_id,
                        issue_type=form_issue_type,
                        priority=form_priority,
                        assignee=form_assignee.strip(),
                        status=form_status,
                        description=form_description.strip(),
                        target_date=formatted_date
                    )
                    if success_id:
                        st.session_state["last_created_work_order"] = {
                            "id": success_id,
                            "product_id": form_product_id,
                            "issue_type": form_issue_type,
                            "priority": form_priority,
                            "assignee": form_assignee.strip(),
                            "status": form_status,
                            "description": form_description.strip(),
                            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "target_date": formatted_date
                        }
                        if "prefilled_work_order" in st.session_state:
                            del st.session_state["prefilled_work_order"]
                        st.rerun()
                    else:
                        st.error("Failed to commit work order to SQLite database.")


        # ==========================================
        # ALWAYS VISIBLE DOWNLOAD WORK ORDER BUTTON
        # ==========================================
        st.markdown("<hr style='margin: 16px 0; border-color: #E5E3DF;'>", unsafe_allow_html=True)
        
        # Build order dict for PDF generation
        asset_options = sorted(df_assets['product_id'].dropna().unique())
        if has_created:
            pdf_order_data = st.session_state["last_created_work_order"]
            dl_lbl = f"📥 Download Work Order #{pdf_order_data['id']} (PDF)"
            dl_fn = f"WorkOrder_{pdf_order_data['id']}.pdf"
        else:
            prefill = st.session_state.get("prefilled_work_order", {})
            draft_prod = prefill.get("product_id") if prefill else (asset_options[0] if asset_options else "N/A")
            draft_issue = prefill.get("issue_type") if prefill else "General Maintenance Inspection"
            draft_priority = prefill.get("priority") if prefill else "Low"
            draft_desc = (
                f"Diagnostics indicate machine health is {prefill.get('health_status', 'N/A')} with risk category {prefill.get('risk_level', 'N/A')}.\n"
                f"Recommended Action: {prefill.get('rec_action', 'Routine inspection of bearings, lubricant levels, and spindle alignment.')}"
            ) if prefill else "Routine preventive maintenance and telemetry calibration."
            if prefill and prefill.get('ai_recommendation'):
                draft_desc += f"\n\nAI Diagnostic Recommendations:\n{prefill.get('ai_recommendation')}"
                
            pdf_order_data = {
                "id": "DRAFT",
                "product_id": draft_prod,
                "issue_type": draft_issue,
                "priority": draft_priority,
                "assignee": "Pending Assignment",
                "status": "Open",
                "description": draft_desc,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "target_date": date.today().strftime("%Y-%m-%d")
            }
            dl_lbl = "📥 Download Draft Work Order (PDF)"
            dl_fn = "WorkOrder_DRAFT.pdf"
            
        try:
            from src.pdf_generator import PDFGenerator
            pdf_gen = PDFGenerator()
            
            ai_cache_key = f"diag_{pdf_order_data['product_id']}"
            ai_rec = st.session_state.get(ai_cache_key, "")
            if not ai_rec and not has_created:
                ai_rec = prefill.get("ai_recommendation", "")
                
            scada_match = df_assets[df_assets['product_id'] == pdf_order_data['product_id']]
            scada_dict = scada_match.iloc[0].to_dict() if not scada_match.empty else None
            
            pdf_bytes = pdf_gen.build_pdf_report(
                order_data=pdf_order_data,
                scada_data=scada_dict,
                ai_recommendations=ai_rec
            )
            
            st.download_button(
                label=dl_lbl,
                data=pdf_bytes,
                file_name=dl_fn,
                mime="application/pdf",
                key="dl_create_tab_always",
                use_container_width=True
            )
        except Exception as pdf_err:
            st.warning(f"Failed to generate PDF: {pdf_err}")


