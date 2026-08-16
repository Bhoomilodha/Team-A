# FactoryLens – Industrial Analytics Platform
## Technical Architecture & Code Blueprint
**Document Status:** Architecture Freeze (Production Ready)  
**Author:** Lead Software Architect & Principal Streamlit Engineer

---

## 1. Final Folder Structure

To keep the workspace clean and avoid deep nested structures while enforcing separation of concerns, the platform will use the following minimal structure:

```
[infosys internhsip project] (Workspace Root)
├── .streamlit/
│   └── config.toml               # Streamlit theme parameters (Light theme, fonts, primary colors)
├── assets/
│   └── custom.css                # Consolidated global styling (card layouts, custom hover states, animations)
├── src/
│   ├── __init__.py
│   ├── components.py             # Pure, stateless UI rendering components (KPI cards, badges, tiles)
│   ├── data.py                   # Data utilities (cached reading, dynamic OEE/Risk score calculation)
│   └── views/
│       ├── __init__.py
│       ├── dashboard.py          # Module 2 page implementation (Executive Dashboard)
│       └── explorer.py           # Module 3 page implementation (Machine Explorer)
├── streamlit_app.py              # Application entry point (routing, session state initialization, global navigation)
└── ai4i2020_ PROJECT DS.csv      # Raw physical dataset (pre-existing in workspace)
```

---

## 2. File Responsibilities

### `streamlit_app.py` (App Entry Point)
* **Why it exists:** Coordinates the application execution. It is the single entry point for Streamlit.
* **What it contains:** Global configuration settings (`st.set_page_config`), global session state initialization, navigation structure (`st.navigation`), layout wrappers (global sidebar navigation), and styling injections.
* **What it should NEVER contain:** Raw data manipulation, business logic calculations, direct SQL/CSV queries, or HTML/JS injection blocks.

### `src/data.py` (Data Access Layer)
* **Why it exists:** Acts as the single source of truth for the dataset. Isolates file I/O and processing from presentation views.
* **What it contains:** Caching loaders (`@st.cache_data`), preprocessing functions (renaming columns, parsing machine categories L/M/H), OEE math, and risk index calculations.
* **What it should NEVER contain:** Streamlit layout elements (`st.columns`, `st.write`), chart-rendering code, or user session state access.

### `src/components.py` (Presentation Layer - Reusable UI)
* **Why it exists:** Prevents duplicate HTML and CSS injections across separate views, ensuring that metrics, status badges, and headers look identical across pages.
* **What it contains:** Stateless helper functions that return clean HTML/CSS strings or render basic visual containers (e.g., standard layout cards, status indicators, custom warnings).
* **What it should NEVER contain:** View-specific layouts or data queries. It must remain purely presentation-focused.

### `src/views/dashboard.py` (Module 2 View)
* **Why it exists:** Renders the plant-wide overview page.
* **What it contains:** Sidebar filter widgets, OEE KPI layouts, aggregate Plotly distributions, OEE calculations, and the primary AgGrid operations monitor.
* **What it should NEVER contain:** Deep machine-level sensor histories or diagnostic detail components.

### `src/views/explorer.py` (Module 3 View)
* **Why it exists:** Renders the detail diagnostic view for individual machines.
* **What it contains:** Asset lookup input, static specifications grid, sensor status dials, and maintenance log submissions.
* **What it should NEVER contain:** Fleet-wide OEE calculations, global comparative charts, or overall factory OEE KPI panels.

---

## 3. Routing Strategy

To maintain a connected platform, FactoryLens will utilize Streamlit’s native dynamic routing API:

```python
# Conceptual Entry Point Routing (in streamlit_app.py)
import streamlit as st

# 1. Page Definition
dashboard_page = st.Page("src/views/dashboard.py", title="Executive Dashboard", icon="📊")
explorer_page = st.Page("src/views/explorer.py", title="Machine Explorer", icon="🔍")

# 2. Navigation Wrapper
pg = st.navigation(
    {"Factory Floor Control": [dashboard_page, explorer_page]}
)

# 3. Execution
pg.run()
```

### Deep-Linking Execution Workflow
1. When a user clicks **"Investigate"** on a row in the AgGrid console inside the Executive Dashboard, the application updates the URL parameters:
   `st.query_params["machine_id"] = chosen_id`
2. The user is redirected to the Machine Explorer view.
3. Upon initialization, the Machine Explorer checks if a query parameter exists:
   `active_id = st.query_params.get("machine_id", None)`
4. If found, the Explorer auto-populates the search bar and displays that machine's diagnostics, bypassing manual searches.

---

## 4. Component Architecture

All UI components are built as stateless Python functions. This avoids component duplicate codes and guarantees consistent branding.

### Core Reusable Components

#### 1. Page & Section Header (`render_section_header`)
* **Signature:** `def render_section_header(title: str, subtitle: str = None) -> None`
* **Outputs:** A structured container displaying bold gunmetal headers (`#2C3539`) and optional muted subtitle summaries.

#### 2. Status Badge (`render_status_badge`)
* **Signature:** `def render_status_badge(status: str) -> str`
* **Outputs:** Generates an inline HTML pill. Maps statuses to safety indicators:
  * `"Optimal"` $\rightarrow$ Green (`#1C7A54` text on `#1C7A541A` bg)
  * `"Warning"` $\rightarrow$ Orange (`#D47A2A` text on `#D47A2A1A` bg)
  * `"Failure"` $\rightarrow$ Red (`#B83E3E` text on `#B83E3E1A` bg)

#### 3. Metric KPI Card (`render_kpi_card`)
* **Signature:** `def render_kpi_card(label: str, value: str, trend: str = None, state: str = "optimal") -> None`
* **Outputs:** Renders a floating white card containing a left-aligned status border and metric values.

---

## 5. State Management Strategy

To ensure seamless transitions and avoid losing data parameters between page redraws, states are managed centrally:

```
[streamlit_app.py (Master Context)]
        │
        ├── initializes st.session_state["fleet_filters"] (Selected lines, OEE settings)
        ├── initializes st.session_state["active_machine_id"] (Selected explorer ID)
        │
        ├──► Passed to [dashboard.py] (Filters update global state)
        └──► Passed to [explorer.py] (Reads active ID to load target dataset)
```

* **Dynamic Filter Updates:** Selecting filters on the dashboard updates `st.session_state["fleet_filters"]` in real time. If the user navigates to the Explorer and back, the Dashboard reads this state dictionary to restore their filter views, preventing redundant setup steps.

---

## 6. Data Loading Strategy

To optimize processing times and keep memory consumption low across multiple operations:

### 1. Cached Raw File Loading
The raw CSV is read once and stored in memory using Streamlit's cache decorator. Column headers are normalized on load to clean up physical symbols (e.g., changing `Air temperature [K]` to `air_temp_k`):
```python
@st.cache_data
def load_raw_dataset(file_path: str) -> pd.DataFrame:
    df = pd.read_csv(file_path)
    # Apply column name mappings and normalize inputs
    return df
```

### 2. Derived High-Performance Dataframes
Instead of processing full datasets in layout loops, we create cached, filtered views:
```python
@st.cache_data
def get_fleet_kpis(df: pd.DataFrame, selected_types: list) -> dict:
    # Calculations for OEE and Failure states
    return kpi_results
```
* **Performance Benefit:** Calculations are processed in less than 5 milliseconds, avoiding recalculation cycles on button clicks.

---

## 7. Styling Strategy

To avoid duplicate style sheets and style injection issues, styling is split into two layers:

1. **Global Constants (`.streamlit/config.toml`)**: Specifies global theme attributes like the primary color (`#2C3539`), background color (`#F6F5F2`), and font family (`sans serif`). This prevents default Streamlit styling elements from rendering.
2. **Consolidated Style Sheet (`assets/custom.css`)**: Contains all manual CSS overrides, including Card styles, scrollbar overrides, AgGrid theme overrides, and button hover states.

### Injecting CSS
The style sheet is injected once in `streamlit_app.py`:
```python
with open("assets/custom.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
```

---

## 8. Performance Strategy

Streamlit redraws pages on every interaction. To keep the interface feeling fast and responsive:

* **Plotly WebGL Rendering:** Scatter charts containing over 10,000 points use `go.Scattergl` instead of basic SVG renderers, shifting graphic computation to the client GPU for smooth panning and zooming.
* **Component-Level Redraws:** Inputs that trigger expensive database operations are grouped inside `st.form` containers. This ensures the app waits until the user clicks "Submit" before redrawing, avoiding redraws on every keystroke.
* **No Raw Copy Loops:** We pass dataframes by reference and use vector math operations instead of row-by-row loops, keeping data calculations fast.

---

## 9. Coding Standards

To ensure the codebase remains clean, readable, and easy to maintain:

### Naming Conventions
* **Directories:** Lowercase, short, using directories as namespaces (e.g., `src/views/`).
* **Python Scripts:** Snake case (e.g., `streamlit_app.py`, `dashboard.py`).
* **Variables & Dataframes:** Lowercase, descriptive (e.g., `df_filtered`, `selected_machine_id`).
* **Functions:** Verb prefix, camel case (e.g., `load_raw_dataset()`, `render_kpi_card()`).

### Code Structure rules
* Every file must start with a docstring explaining its exact responsibility.
* Imports must be organized alphabetically, grouped by standard library, third-party libraries, and internal imports.
* Hardcoded constants (e.g., default OEE parameters) are defined at the top of the file as uppercase constants (e.g., `DEFAULT_OEE_LIMIT = 90.0`).

---

## 10. Development Roadmap

```mermaid
gantt
    title FactoryLens Implementation Phases
    dateFormat  YYYY-MM-DD
    section Phase 1: Core Setup
    Workspace Setup & Config Init        :active, p1_1, 2026-07-15, 1d
    Implement cached data loaders        :active, p1_2, after p1_1, 1d
    Global layout & CSS Integration      :p1_3, after p1_2, 1d
    section Phase 2: Components
    Stateless rendering functions        :p2_1, after p1_3, 1d
    Plotly design template integration   :p2_2, after p2_1, 1d
    section Phase 3: Dashboard View
    Sidebar filters & KPI blocks         :p3_1, after p2_2, 1d
    AgGrid & deep-linking routes         :p3_2, after p3_1, 1d
    section Phase 4: Explorer View
    Asset search & Telemetry panels      :p4_1, after p3_2, 1d
    Interactive actions & diagnostics    :p4_2, after p4_1, 1d
    section Phase 5: Verification
    System verification & final checks   :p5_1, after p4_2, 1d
```

### Detailed Roadmap Steps

#### Step 1: Core Workspace & Data Pipeline Setup
* Create config files (`.streamlit/config.toml`, `assets/custom.css`).
* Write `src/data.py` to establish the data load pipeline, caching functions, and column renaming rules.

#### Step 2: Global Framework Layout
* Implement `streamlit_app.py` routing, configure page titles, and set up state keys in `st.session_state`.
* Verify that custom CSS is injected correctly.

#### Step 3: Pure UI Component Construction
* Build `src/components.py` containing KPI card and badge components.
* Build Plotly layout dictionaries to standardize chart themes.

#### Step 4: Executive Dashboard View (Module 2)
* Implement `src/views/dashboard.py` with line filters and OEE metric cards.
* Add failure distribution charts and the primary AgGrid table.
* Map AgGrid selection events to URL query parameters.

#### Step 5: Machine Explorer View (Module 3)
* Implement `src/views/explorer.py` to read active IDs from URL parameters.
* Add sensor gauges, scatter charts, and the maintenance checklist form.

#### Step 6: System Verification & Polish
* Run memory profiling checks.
* Review all view layouts for consistency, ensuring there are no redundant rendering passes or dead code blocks.

---

## 11. Final Architecture Audit & Verification

Before finalizing the architecture, we verify:

* **No Duplicate Files:** Layout components reside strictly inside `src/components.py`; database queries reside strictly inside `src/data.py`.
* **No Unnecessary Folders:** No nested templates or redundant view subdirectories are created.
* **No Redundant Components:** Reusable headers and KPI cards are defined once, eliminating duplicate styling code.
* **No Unnecessary Dependencies:** The design maps cleanly to `Streamlit`, `Plotly`, `streamlit-aggrid`, and `Pandas` libraries, using native components.
* **Minimal, Maintainable Architecture:** The platform uses a clean 5-file codebase, making it easy to test, deploy, and scale.
