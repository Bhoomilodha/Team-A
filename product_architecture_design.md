# APEX-PM: Enterprise Predictive Maintenance Platform
## Product Architecture & UX Design Blueprint

This document defines the product architecture, user experience (UX) strategy, navigation flow, and technical data design for the **APEX-PM (Advanced Predictive Enterprise eXperience - Predictive Maintenance)** platform. Built for the modern factory floor and executive suites, APEX-PM visualizes telemetry and diagnostic data from the AI4I 2020 Predictive Maintenance dataset.

---

## 1. Product Vision

**APEX-PM** is a high-density, action-oriented industrial intelligence platform that bridges the gap between executive factory oversight and granular machine diagnostics. 

Rather than presenting static, passive charts, the platform transforms sensor telemetry into actionable operational workflows. The vision is to reduce **Unplanned Downtime (UDT)** and optimize **Total Equipment Effectiveness (TEE)** by establishing a clear, multi-tiered narrative:
- **Module 2 (Executive Dashboard):** Answers *"What is the health and risk profile of my entire fleet?"*
- **Module 3 (Machine Explorer):** Answers *"Why is this specific machine failing, and what mechanical parameters are driving the anomaly?"*

By using a unified dark-mode industrial design system, high-contrast indicators, and seamless drill-down navigation, APEX-PM brings Tesla-like manufacturing efficiency to plant managers, reliability engineers, and operational executives.

---

## 2. User Personas

### Persona A: The Operational Executive (e.g., VP of Manufacturing)
* **Goal:** Maximize overall plant throughput, minimize capital expenditure (CapEx) on replacement parts, and ensure plant-wide safety.
* **Pain Points:** Lacks a single source of truth for factory health; struggles to understand how machine failures impact bottom-line revenue.
* **Platform Usage:** Opens Module 2 on a tablet during morning walk-throughs and projects it during weekly executive reviews.

### Persona B: The Plant Manager
* **Goal:** Meet daily/weekly production targets, manage shift schedules, and coordinate maintenance windows with minimal disruption.
* **Pain Points:** Sudden, unexpected machine stoppages that throw off production timelines and require emergency logistics.
* **Platform Usage:** Keeps Module 2 active on a secondary monitor to monitor line statuses, shifting to Module 3 if a critical alarm is triggered.

### Persona C: The Maintenance Reliability Engineer
* **Goal:** Diagnose root causes of mechanical degradation, execute repairs quickly, and sign off on machine safety.
* **Pain Points:** Vague alarms (e.g., "Machine Overheated") without specific sensor history or context, leading to time-consuming trial-and-error diagnostics.
* **Platform Usage:** Operates deep inside Module 3 on a ruggedized laptop directly next to the physical machine, analyzing high-resolution telemetry.

---

## 3. Information Architecture (IA)

The data model is structured hierarchically to mirror the physical layout of modern smart factories:

```
[Enterprise Fleet Level]
   ├── Module 2: Global KPI Indicators (OEE, Failure Rate, MTTR)
   ├── Fleet Segmentation (Low, Medium, High Quality Variants)
   └── Risk Heatmap (By Machine Type & Failures: Heat, Torque, Overstrain)
        │
        └───► [Individual Asset Level] (Drill-Down / Deep-Link Linkage)
                 ├── Module 3: Static Specifications (Product ID, Serial, Type)
                 ├── Live Status Ribbon (Real-Time Sensor Values vs. Normal Baselines)
                 ├── Critical Anomaly Indicators (Failure Mode Checkboxes)
                 └── Telemetry Cross-Plots (RPM vs. Torque, Tool Wear Accumulation)
```

---

## 4. Navigation Flow

To maintain a cohesive platform experience while keeping pages decoupled (as per constraints), the navigation flow uses a **Deep-Link Architecture**. 

```mermaid
graph TD
    M2[Module 2: Executive Dashboard] -->|1. Spot Risk Asset in AgGrid / Heatmap| M2_Alert[Asset Alert: e.g., L47181 - High Risk]
    M2_Alert -->|2. Click 'Drill Down' / Query Param Redirect| M3[Module 3: Machine Explorer]
    M3 -->|3. Auto-loads Asset L47181 via URL State| M3_Active[Active Asset Diagnostics]
    M3_Active -->|4. Resolve/Log Action| M3_NavBack[Click 'Back to Fleet View']
    M3_NavBack -->|5. Redirect with Filter Maintained| M2
```

* **Dynamic URL Syncing:** Navigation uses Streamlit's native URL query parameters (e.g., `?page=machine_explorer&machine_id=L47181`). This allows an engineer to click a row in Module 2 and land directly on the correct machine in Module 3 with one click.

---

## 5. Screen Hierarchy

### Module 2: Executive Dashboard
1. **Global Utility Header:** Global filters (Machine Type: L/M/H, Health Status, Failure Modes) and theme toggles.
2. **High-Impact KPI Ribbon:** Row of primary cards (Total Fleet Size, Actively Failing Assets, Mean Time Between Failures [MTBF], Fleet Average Tool Wear).
3. **Primary Spatial Visualizations (Plotly):** Multi-dimensional plots demonstrating overall distribution patterns (e.g., Failure Modes vs. Machine Types).
4. **Interactive Action Table (AgGrid):** High-density list of all machines. Row styling indicates danger levels (e.g., red row for active failures, orange for high wear). Includes a fast click-to-explore action link.

### Module 3: Machine Explorer
1. **Asset Search & Loadout Header:** Dynamic autocomplete search bar supporting Product ID and Serial searches.
2. **Asset Profile Card (Static Specs):** Displaying manufacturing class (Low/Medium/High quality variant), serial tracking, and age.
3. **Live Telemetry Gauges:** High-contrast progress bars and indicator lights reflecting Air Temp, Process Temp, Rotational Speed, Torque, and Tool Wear.
4. **Correlation & Trend Workspace:** Plotly graphs showing historical telemetry traces, highlighted with shade boxes showing safe operational envelopes.
5. **Interactive Diagnostic Checklist:** Form to sign off on specific failure root causes (Heat Dissipation, Power Failure, Overstrain, Tool Wear, Random Failures) with logging options.

---

## 6. Detailed User Journey

```mermaid
sequenceDiagram
    autonumber
    actor PM as Plant Manager
    actor ME as Maintenance Engineer
    participant M2 as Executive Dashboard (Module 2)
    participant M3 as Machine Explorer (Module 3)

    PM->>M2: Views dashboard, notes active failures count is 3.
    PM->>M2: Uses Sidebar Filter to isolate 'Low Quality (L)' variant machines.
    M2->>M2: Re-renders OEE gauges and updates failure heatmaps.
    PM->>M2: Spots asset "L47181" showing 'High Risk' of Overstrain Failure.
    PM->>M2: Clicks "Investigate L47181" button in the AgGrid row.
    M2->>M3: Redirects to Machine Explorer via URL Query Param (?machine_id=L47181)
    ME->>M3: Opens the link on his ruggedized tablet at the machine bay.
    M3->>ME: Displays real-time sensor dials (Torque is in the red zone; Tool Wear is 180 min).
    ME->>M3: Evaluates the Torque vs. RPM scatter plot inside M3.
    ME->>ME: Performs physical inspection, replaces the worn spindle.
    ME->>M3: Marks "Tool Wear Failure Resolved" in diagnostic check.
    ME->>M2: Clicks "Back to Fleet Health" to verify the overall failure count drops to 2.
```

---

## 7. Module Relationship & System Architecture

The two modules act as the **Macro** and **Micro** lenses of the same physical plant:

| Aspect | Module 2: Executive Dashboard (Macro) | Module 3: Machine Explorer (Micro) |
| :--- | :--- | :--- |
| **Focus** | Fleet-wide patterns, OEE, health distributions, and systemic risk. | Single asset deep-dive, raw sensor correlations, and maintenance logs. |
| **Core Query** | *“Which lines or machine types are causing the most downtime right now?”* | *“What mechanical tolerances are being violated on machine X?”* |
| **Target User** | Executives, Plant Managers, Maintenance Schedulers. | Reliability Engineers, Field Technicians. |
| **Data Aggregation**| Grouped by Type (L/M/H), summed downtime costs, averaged wear rates. | Raw timeseries telemetry, specific serial numbers, and exact sensor metrics. |

---

## 8. Data Segmentation: What belongs ONLY in Module 2

To prevent information overload and clutter, the following data attributes and visualizations must reside **exclusively** in Module 2:
- **Fleet-Wide Aggregations:** Total production count, cumulative failure rates, and percentage breakdown of failure types.
- **Comparative Multi-Asset Charts:** Side-by-side bar charts comparing failure rates between Low (L), Medium (M), and High (H) quality variants.
- **Global Financial Metrics:** Estimated cost of downtime calculated across the entire facility (e.g., aggregate dollars lost per minute of outage).
- **Risk Heatmaps:** A 2D histogram displaying Machine Type vs. Failure Mode, immediately identifying if "L" type machines suffer disproportionately from "Overstrain Failure."

---

## 9. Data Segmentation: What belongs ONLY in Module 3

To ensure technical depth for the maintenance team, the following diagnostics must reside **exclusively** in Module 3:
- **Raw Sensor Telemetry Over Time:** Dynamic line charts showing high-frequency readings of individual sensors (e.g., exact Torque values over the last 100 cycles).
- **Asset Metadata Details:** Specific manufacturing serial tags, installation dates, and historic maintenance intervention logs.
- **Multi-Sensor Scatter Plots (XY Analysis):** Point clouds plotting Process Temperature against Air Temperature, or Torque against Rotational Speed, to map out mechanical breakdown envelopes.
- **Diagnostic Action Checklist:** Interactive form inputs allowing field engineers to log field observations, flag sensor calibration issues, or confirm parts replacement.

---

## 10. Data Flow & State Management

Streamlit executes scripts from top to bottom on user interaction. To maintain high performance and prevent unnecessary reloading, we implement a robust data architecture:

```
[Persistent CSV / Database Storage]
               │
               ▼
   [st.cache_data (Global Loader)]
               │
       ┌───────┴───────┐
       ▼               ▼
  [Module 2]      [Module 3]
       │               │
       ├────────◄──────┘ (Dynamic URL Parameters: ?machine_id=X)
       ▼
  [st.session_state (Temporary User Interactions & Active Selections)]
```

* **Centralized Data Loader with Caching:**
  A shared utility loader reads the AI4I dataset and applies standard preprocessing (e.g., mapping `Type` columns to human-readable strings like `Low Quality (L)`). This is wrapped in `@st.cache_data` to ensure sub-second loads.
* **Inter-Module Routing via URL State:**
  To link the pages without importing modules into each other, the app parses URL parameters:
  ```python
  # Conceptual State Capture in streamlit_app.py
  query_params = st.query_params
  if "machine_id" in query_params:
      st.session_state.active_machine = query_params["machine_id"]
  ```

---

## 11. Enterprise UX Principles

To match the standards of tier-one industrial software (Siemens MindSphere, ABB Ability), APEX-PM adheres to these design rules:

### High Information Density with Clean Visual Hierarchy
Industrial users prefer dense data presentation over sparse white space. We use tight layouts, styled headers, and clean grid systems to maximize screen space while keeping it legible.

### High-Contrast Status Colors
Color must always convey critical information.
* **Normal Operation:** `#00E676` (Electric Green)
* **Pre-Warning / High Wear:** `#FFD600` (Amber Yellow)
* **Critical Failures:** `#FF1744` (Signal Red)
* **Background Theme:** Deep charcoal `#121212` to `#1E1E1E` to reduce eye strain in dimly lit control rooms.

### Defensive Design Actions
All state-modifying actions (such as logging a repair in Module 3) require a confirm checkbox. This prevents accidental submissions on mobile or ruggedized touchscreen devices.

---

## 12. Recommended Layout Design

### Module 2: Fleet Dashboard Layout

```
+-------------------------------------------------------------------------------+
| [APEX-PM] Fleet Health Center                 | Filter: [Type] [Status] [Mode]|
+-------------------------------------------------------------------------------+
|  +------------------+  +------------------+  +------------------+  +-------+  |
|  | Active Fleet: 10k|  | Active Alarms: 4 |  | Fleet OEE: 94.2% |  | MTTR  |  |
|  +------------------+  +------------------+  +------------------+  +-------+  |
+-------------------------------------------------------------------------------+
|  +-------------------------------------+  +--------------------------------+  |
|  | Plotly: Failure Distribution        |  | Plotly: Torque vs RPM Heatmap  |  |
|  |                                     |  |                                |  |
|  +-------------------------------------+  +--------------------------------+  |
+-------------------------------------------------------------------------------+
|  [AgGrid: Active Asset Monitoring Console]                                    |
|  +---------+-----------+---------------+------------+-----------+----------+  |
|  | Asset ID| Class     | Tool Wear     | Status     | Risk Score| Action   |  |
|  +---------+-----------+---------------+------------+-----------+----------+  |
|  | L47181  | Low (L)   | 180 min (High)| CRITICAL   | 94%       | [Inspect]|  |
|  | M14860  | Med (M)   | 42 min (Norm) | OPTIMAL    | 12%       | [Inspect]|  |
|  +---------+-----------+---------------+------------+-----------+----------+  |
+-------------------------------------------------------------------------------+
```

### Module 3: Machine Explorer Layout

```
+-------------------------------------------------------------------------------+
| [APEX-PM] Asset Diagnostics                  | Search: [Enter Product ID... Q]|
+-------------------------------------------------------------------------------+
|  +-------------------------------------+  +--------------------------------+  |
|  | Asset Profile: L47181               |  | Active Alarms Status           |  |
|  | - Class: Low Quality Variant        |  | [!] Heat Dissipation Failure   |  |
|  | - Tool Wear: 180 min (Threshold 200)|  | [!] Torque / Power Deviation   |  |
|  +-------------------------------------+  +--------------------------------+  |
+-------------------------------------------------------------------------------+
|  +-------------------------------------------------------------------------+  |
|  | Telemetry Stream (Process Temp, Air Temp, Torque, RPM)                  |  |
|  | [Gauge 1: Temp] [Gauge 2: Speed] [Gauge 3: Torque] [Gauge 4: Tool Wear] |  |
|  +-------------------------------------------------------------------------+  |
+-------------------------------------------------------------------------------+
|  +-------------------------------------+  +--------------------------------+  |
|  | Plotly: Multi-Sensor Correlation   |  | Diagnostic Action Logging Form |  |
|  | (RPM vs. Torque Scatter with safe   |  | [ ] Trigger Spindle Swap       |  |
|  | operation window outline)           |  | [ ] Calibrate Thermal Couple   |  |
|  |                                     |  | [ Submit Maintenance Report ]  |  |
|  +-------------------------------------+  +--------------------------------+  |
+-------------------------------------------------------------------------------+
```

---

## 13. Professional Dashboard Sections

### Module 2 (Fleet Analytics)
- **Fleet Sentinel (KPI Row):** Real-time count of total assets, active failures, mean time between failures (MTBF), and fleet-wide wear rates.
- **Failure Matrix (Plotly Heatmap):** Cross-comparison of machine classes (L/M/H) against the 5 failure modes (Heat Dissipation, Power Failure, Overstrain, Tool Wear, Random).
- **Operating Envelope Scatter (Plotly WebGL):** Plots all machines on a Torque-RPM axes to quickly identify outliers operating outside nominal bounds.
- **Operations Console (AgGrid):** Interactive table featuring server-side pagination, multi-column sorting, and row color-coding based on live warning risk scores.

### Module 3 (Asset Diagnostics)
- **Asset Dossier:** Displaying Product ID, Type classification, and calculated lifecycle stage.
- **Telemetry Live-Feed Dials:** Dynamic gauges tracking current Air Temp, Process Temp, Rotational Speed, Torque, and Tool Wear against defined failure thresholds.
- **Sensor Co-variance Plots:** Dual-axis charts illustrating how Torque tracks against RPM over time, helping engineers spot anomalous physical friction.
- **Diagnostic Panel:** Input form where engineers select the suspected physical failure cause, document observations, and submit records to the database.

---

## 14. Premium Interaction Ideas

### Interactive Safe Operating Envelope
In Module 3, the Torque vs. RPM scatter plot features a shaded rectangle representing the "Nominal Operating Envelope" (derived from the dataset's normal operating limits). 

If the active asset's coordinates wander outside this box, the background glows amber. Hovering over outlying points reveals their distance from nominal standards.

```
Torque (Nm)
  ^
  |      +------------------+
  |      |   Nominal Zone   |    * <-- Outlier Asset (Glows Red on Hover)
  |      |                  |
  |      |                  |
  |      +------------------+
  |
  +--------------------------------------> RPM
```

### Parameter Simulation Sliders
A dynamic dashboard feature in Module 3 that simulates adjustments to physical variables. 

Engineers can drag sliders to simulate changes in **Rotational Speed (RPM)** or **Process Temperature** to estimate how they affect torque requirements. This provides a simple way to verify safe speed targets without running physical hardware tests.

---

## 15. Three Advanced Enterprise Features (Non-ML)

These features improve operational decision-making without using complex machine learning algorithms, relying instead on clean heuristics and calculations:

### Feature 1: Calculated Risk Scoring Matrix (Dynamic Heuristic Scoring)
Instead of a simple "yes/no" failure binary, this feature calculates a real-time risk percentage for each asset using a multi-factor formula based on dataset limits:
$$\text{Risk Score} = (w_1 \times T_{\text{diff\_ratio}}) + (w_2 \times \tau_{\text{ratio}}) + (w_3 \times W_{\text{ratio}})$$
Where:
- $T_{\text{diff\_ratio}}$ is the ratio of (Process Temp - Air Temp) to the typical failure threshold of 8.6 K.
- $\tau_{\text{ratio}}$ is the torque reading compared to maximum mechanical tolerances (e.g., > 65 Nm or < 15 Nm).
- $W_{\text{ratio}}$ is the cumulative Tool Wear divided by the 200-minute wear limit.
- $w_1, w_2, w_3$ are weightings adjusted to reflect your specific operation.

This highlights rising mechanical fatigue *before* a failure occurs, allowing maintenance to be scheduled proactively.

### Feature 2: Downtime Financial Risk Index (Real-time Loss Calculator)
An executive calculator in Module 2 that translates physical machine risk into daily business metrics. It maps the machine types to custom financial models:
- **Type H (High Quality):** High production value ($150/minute downtime).
- **Type M (Medium Quality):** Medium production value ($90/minute downtime).
- **Type L (Low Quality):** Standard production value ($50/minute downtime).

The system multiplies the asset's active Risk Score by its quality variant downtime rate to generate an **Estimated Financial Risk (EFR)** metric:
$$\text{EFR} = \text{Risk Score (\%)} \times \text{Downtime Rate (\$/min)} \times \text{Average Repair Window (min)}$$
This helps plant managers prioritize repair budgets based on business value rather than just physical alarms.

### Feature 3: Tool-Wear Life-Expectancy Gauge (Cumulative Degradation)
A physical progress bar in Module 3 that displays wear-out projections. Using the dataset's cumulative tool wear values (0 to 240+ minutes), it estimates remaining tool life based on current cycle speeds.

* **Heuristic:** Calculates the rate of wear accumulation over time. If a machine runs at elevated speeds (> 1800 RPM) or under high torque conditions, it applies a multiplier (e.g., 1.5x) to the projected tool-wear rate. 
* This shows the operator the remaining cycle time before the next scheduled tool change.

---

## 16. Technical Stack Mapping (Streamlit Components)

Here is how the plan maps to specific Python libraries and Streamlit APIs:

* **Grid and Tables:** Use `streamlit-aggrid` for the Operations Console, applying custom JavaScript injection to style rows based on failure status.
* **Layouts and Containers:** Use `st.columns` for side-by-side metric charts, `st.tabs` to separate diagnostic charts, and `st.sidebar` for global filtering.
* **Metrics:** Use `st.metric` with delta indicators to show changes in daily failure counts and OEE rates.
* **Data Visualization:** Use `plotly.graph_objects` for detailed 2D scatter plots and heatmaps, configuring WebGL renderers for fast, responsive charts.
* **Styling Customizations:** Inject a custom CSS block using `st.markdown(unsafe_allow_html=True)` to define dark mode aesthetics, clean font styling, and glowing card borders.
