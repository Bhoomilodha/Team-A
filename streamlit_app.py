import streamlit as st

# 1. Page Scaffolding and Layout Meta Parameters
st.set_page_config(
    page_title="FactoryLens - Industrial Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize login session state
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

# 2. Inject central custom CSS stylesheet
try:
    with open("assets/custom.css") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    st.warning("Branding configuration: custom.css stylesheet not found. Operating with standard theme layout.")

# Render Login Screen if not logged in
if not st.session_state["logged_in"]:
    st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)
    col_log1, col_log2 = st.columns([5, 6], gap="large")
    
    with col_log1:
        st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)
        log_col1, log_col2, log_col3 = st.columns([1, 8, 1])
        with log_col2:
            st.image("assets/logo.png", use_container_width=True)
            st.markdown(
                """<div style="text-align: center; font-size: 20px; font-weight: 600; color: #2C3539; margin-top: 24px; font-style: italic; letter-spacing: 0.05em;">"Monitor. Analyze. Prevent."</div>""",
                unsafe_allow_html=True
            )
        
    with col_log2:
        st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(
                """<div style="margin-bottom: 24px;"><h2 class="login-card-title">Welcome Back</h2><div class="login-card-subtitle">Sign in to continue to FactoryLens</div></div>""",
                unsafe_allow_html=True
            )
            
            user = st.text_input("Username or Email Address", placeholder="Enter username", key="login_username")
            password = st.text_input("Password", type="password", placeholder="Enter password", key="login_password")
            
            rem_col, forgot_col = st.columns([1, 1])
            with rem_col:
                remember = st.checkbox("Remember Me", value=True)
            with forgot_col:
                st.markdown("<div style='text-align: right; padding-top: 4px;'><a href='#' style='font-size: 12px; color: #8C7D70; text-decoration: none;'>Forgot Password?</a></div>", unsafe_allow_html=True)
                
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            login_btn = st.button("Sign In", use_container_width=True, type="primary")
            
            st.markdown(
                """<div style="text-align: center; margin-top: 16px; font-size: 12px; color: #6B7280;">Demo Credentials: <code>admin</code> / <code>admin</code></div><div class="login-footer-text">🔒 Secure Enterprise Access • Version 1.0</div>""",
                unsafe_allow_html=True
            )
            
            if login_btn:
                if user == "admin" and password == "admin":
                    with st.spinner("Authorizing credentials... Readying SCADA nodes..."):
                        import time
                        time.sleep(1)
                    st.session_state["logged_in"] = True
                    st.toast("Success: Authorized credentials.")
                    st.rerun()
                else:
                    st.error("Invalid credentials. Please use admin / admin.")
                    
    st.stop()

# 3. Sidebar Branding Block
st.sidebar.markdown(
    """
    <div style="padding: 10px 0px 20px 0px; border-bottom: 1px solid #E5E3DF; margin-bottom: 25px;">
        <span style="font-size: 22px; font-weight: 700; color: #2C3539; letter-spacing: -0.04em;">FactoryLens</span><br>
        <span style="font-size: 10px; font-weight: 700; color: #8C7D70; text-transform: uppercase; letter-spacing: 0.08em; display: inline-block; margin-top: 2px;">Industrial Analytics Platform</span>
    </div>
    """,
    unsafe_allow_html=True
)

# 4. Import View Runners
from src.views.dashboard import run_dashboard
from src.views.explorer import run_explorer
from src.views.ai_assistant import run_ai_assistant
from src.views.work_orders import run_work_orders
from src.views.preventive_maintenance import run_preventive_maintenance

# 5. Dynamic Routing via st.Page
dashboard_page = st.Page(
    run_dashboard, 
    title="Executive Dashboard", 
    icon="📊", 
    default=True
)
explorer_page = st.Page(
    run_explorer, 
    title="Machine Explorer", 
    icon="🔍"
)
ai_page = st.Page(
    run_ai_assistant,
    title="AI Maintenance Assistant",
    icon="🤖"
)
work_orders_page = st.Page(
    run_work_orders,
    title="Work Order Console",
    icon="📋"
)
pm_page = st.Page(
    run_preventive_maintenance,
    title="Preventive Maintenance",
    icon="⚙️"
)

# 6. Global Navigation Execution
pg = st.navigation(
    {
        "Operational Operations": [dashboard_page, explorer_page, ai_page, work_orders_page, pm_page]
    }
)

# 7. Global State Pre-Initialization
if "fleet_filters" not in st.session_state:
    st.session_state["fleet_filters"] = {}
if "selected_machine_id" not in st.session_state:
    st.session_state["selected_machine_id"] = None

# 8. Render custom horizontal top navigation bar
nav_cols = st.columns([2.5, 8, 1.5])
with nav_cols[0]:
    st.markdown(
        """
        <div style="display: flex; align-items: center; padding-top: 4px;">
            <span style="font-size: 18px; font-weight: 700; color: #2C3539; letter-spacing: -0.04em;">FactoryLens</span>
        </div>
        """,
        unsafe_allow_html=True
    )

active_title = st.session_state.get("active_page_title", "Executive Dashboard")

with nav_cols[1]:
    tab_cols = st.columns(5)
    pages_meta = [
        {"title": "Executive Dashboard", "page_key": dashboard_page},
        {"title": "Machine Explorer", "page_key": explorer_page},
        {"title": "AI Maintenance Assistant", "page_key": ai_page},
        {"title": "Work Order Console", "page_key": work_orders_page},
        {"title": "Preventive Maintenance", "page_key": pm_page}
    ]
    for idx, page in enumerate(pages_meta):
        with tab_cols[idx]:
            is_active = (page["title"] == active_title)
            btn_type = "primary" if is_active else "secondary"
            if st.button(page["title"], key=f"nav_btn_{idx}", type=btn_type, use_container_width=True):
                st.switch_page(page["page_key"])

with nav_cols[2]:
    if st.button("Logout", key="btn_logout_top", type="secondary", use_container_width=True):
        st.session_state["logged_in"] = False
        st.rerun()

st.markdown("<div style='margin-bottom: 20px; border-bottom: 1px solid #E5E3DF;'></div>", unsafe_allow_html=True)

# Run active view page
pg.run()

# 9. Global Footer Branding Block
st.sidebar.markdown(
    """
    <div style="position: fixed; bottom: 15px; left: 15px; font-size: 10px; color: #6B7280; font-weight: 500;">
        FactoryLens Enterprise v1.0<br>
        SCADA System Sync Live
    </div>
    """,
    unsafe_allow_html=True
)
