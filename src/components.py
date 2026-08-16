import streamlit as st

def render_section_header(title: str, subtitle: str = None) -> None:
    """
    Renders a unified page title header matching the Slate Steel industrial design.
    """
    header_html = f"""
    <div class="fade-in-container" style="margin-bottom: 24px; padding-bottom: 8px; border-bottom: 1px solid #E5E3DF;">
        <h2 style="color: #2358D8; font-size: 22px; font-weight: 600; margin: 0; letter-spacing: -0.02em;">{title}</h2>
        {f'<p style="color: #8C7D70; font-size: 13px; margin: 4px 0 0 0; font-weight: 400;">{subtitle}</p>' if subtitle else ''}
    </div>
    """
    st.markdown(header_html, unsafe_allow_html=True)

def render_page_title(title: str, category: str = "OPERATIONS") -> None:
    """
    Renders an enterprise category breadcrumb label followed by a bold page title.
    """
    title_html = f"""
    <div class="fade-in-container" style="margin-bottom: 20px;">
        <div style="font-size: 10px; font-weight: 700; color: #8C7D70; text-transform: uppercase; letter-spacing: 0.1em; margin-bottom: 2px;">{category}</div>
        <h1 style="color: #2358D8; font-size: 26px; font-weight: 700; margin: 0; letter-spacing: -0.03em;">{title}</h1>
    </div>
    """
    st.markdown(title_html, unsafe_allow_html=True)

def render_kpi_card(label: str, value: str, trend: str = None, is_positive: bool = True, state: str = "optimal") -> None:
    """
    Renders a custom styled metric card with status borders and entrance transitions.
    """
    trend_class = "trend-up" if is_positive else "trend-down"
    trend_html = f'<div class="kpi-trend {trend_class}">{trend}</div>' if trend else ''
    
    card_html = (
        f'<div class="fade-in-container" style="height: 100%;">'
        f'<div class="kpi-container kpi-indicator-{state.lower()}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'{trend_html}'
        f'</div>'
        f'</div>'
    )
    st.markdown(card_html, unsafe_allow_html=True)


def get_status_badge_html(status: str) -> str:
    """
    Returns the raw HTML string for inline status badges to render in tables or metadata text.
    """
    status_clean = status.upper().strip()
    if status_clean in ['OPTIMAL', 'COMPLETED', 'SCHEDULED']:
        return f'<span class="badge badge-optimal">{status.capitalize()}</span>'
    elif status_clean in ['WARNING', 'UPCOMING', 'IN PROGRESS']:
        return f'<span class="badge badge-warning">{status.capitalize()}</span>'
    elif status_clean in ['CRITICAL', 'OVERDUE', 'FAILED']:
        return f'<span class="badge badge-failure">{status.capitalize()}</span>'
    return f'<span class="badge" style="color: #8C7D70; background-color: rgba(140, 125, 112, 0.08); border-color: rgba(140, 125, 112, 0.16);">{status.capitalize()}</span>'


def render_insight_panel(insights: list) -> None:
    """
    Renders the executive action insights list within a clean container.
    """
    list_items = "".join([f"<li>{item}</li>" for item in insights])
    panel_html = f"""
    <div class="fade-in-container insight-panel">
        <div class="insight-header">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#2C3539" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="10"></circle>
                <line x1="12" y1="16" x2="12" y2="12"></line>
                <line x1="12" y1="8" x2="12.01" y2="8"></line>
            </svg>
            <span style="font-weight: 600; color: #2C3539;">Operational Alert Summary & Insights</span>
        </div>
        <ul class="insight-list">
            {list_items}
        </ul>
    </div>
    """
    st.markdown(panel_html, unsafe_allow_html=True)

def render_empty_state(message: str, subtitle: str = None, icon_type: str = "search") -> None:
    """
    Renders an elegant dashboard empty state placeholder.
    """
    icon_svg = ""
    if icon_type == "search":
        icon_svg = """
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#8C7D70" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
        </svg>
        """
    else:
        icon_svg = """
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#8C7D70" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path>
            <line x1="12" y1="9" x2="12" y2="13"></line>
            <line x1="12" y1="17" x2="12.01" y2="17"></line>
        </svg>
        """
        
    empty_html = f"""
    <div class="fade-in-container empty-state-container">
        <div>{icon_svg}</div>
        <div class="empty-state-title">{message}</div>
        {f'<div class="empty-state-subtitle">{subtitle}</div>' if subtitle else ''}
    </div>
    """
    st.markdown(empty_html, unsafe_allow_html=True)

def render_divider() -> None:
    """
    Renders an elegant horizontal divider with a fade gradient.
    """
    st.markdown('<hr class="custom-divider">', unsafe_allow_html=True)
