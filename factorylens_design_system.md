# FactoryLens – Industrial Analytics Platform
## Design System & UI Architecture (Version 1.0)
**Document Status:** Internal Handoff Document (Production Ready)  
**Author:** Principal Product Designer & UX Architect

---

## 1. Complete Design System (The "Warm Concrete & Steel" Light Theme)

Industrial control environments are characterized by high stress, variable lighting, and long shifts. Default blue-white dashboards create cognitive fatigue and screen glare. This design system uses a specialized, warm-toned light theme inspired by tactile physical instrumentation, sand-blasted metals, and raw industrial materials.

### Color Palette & Usability Rationale

| Token Name | Hex Code | Visual Sample / Analogy | Purpose & Usability Rationale |
| :--- | :--- | :--- | :--- |
| **Brand Primary** | `#2C3539` | Gunmetal / Slate Steel | The primary anchor for headers, active tab highlights, and structural icons. Provides high contrast without the starkness of pure black. |
| **Brand Secondary** | `#8C7D70` | Muted Bronze / Ochre | Secondary text, subheadings, and nominal indicator baselines. Establishes a premium, engineered look. |
| **Canvas Background**| `#F6F5F2` | Fine Sand / Concrete Dust | A warm, low-contrast neutral background. Minimizes eye strain during 12-hour operator shifts under fluorescent factory lights. |
| **Surface (Card) Background** | `#FFFFFF` | Matte Alabaster | Pure white surface with soft opacity. Creates high-contrast nesting zones for critical sensor metrics and charts. |
| **Neutral Border** | `#E5E3DF` | Polished Nickel | Thin, crisp structural borders. Visually separates dense grids without adding heavy grid lines. |
| **State: Optimal** | `#1C7A54` | Sage / Muted Emerald | Normal operational state. Muted enough to avoid cluttering the screen when 95% of machines are running fine, but distinct enough to signify safety. |
| **State: Degrading** | `#D47A2A` | Copper Orange | High wear, torque anomalies, or thermal deviation warnings. Indicates dynamic wear *before* a hard fault triggers. |
| **State: Critical** | `#B83E3E` | Iron Oxide Red | Active machine failure (Heat Dissipation, Power Failure, Overstrain, Tool Wear). Demands immediate physical intervention. |

---

### Typography & Font Hierarchy

The system uses standard sans-serif system fonts (`Segoe UI`, `SF Pro Display`, `Roboto`) to guarantee sub-second rendering speeds in native Streamlit containers.

* **Page Title (Header):** `24px` | Semi-Bold (600) | Color: `#2C3539` | Tracking: `-0.02em` (High impact, structural page identifier)
* **Section Heading:** `18px` | Medium (500) | Color: `#2C3539` | Margin-Bottom: `16px` (Categorizes dashboard zones)
* **Metric Callout (Number):** `32px` | Light/Regular (300/400) | Color: `#2C3539` (Large, clean, human-readable numbers)
* **Body / Label:** `13px` | Regular (400) | Color: `#60686B` (Optimal density for metadata and sensor labels)
* **Micro-Data / Timestamp:** `11px` | Mono (Regular) | Color: `#8C7D70` (Used for raw timestamps, hex codes, and serial registers)

---

### Structural Accents: Radius & Shadows

To mimic precision-machined mechanical interfaces:

* **Border Radius:** `8px` (`medium` token) for all cards, buttons, and tables. Avoids the childish look of overly rounded buttons while softening sharp, raw layout splits.
* **Elevated Shadows:** `0 2px 8px -2px rgba(44, 53, 57, 0.06), 0 1px 3px 0 rgba(44, 53, 57, 0.04)`. A very soft, warm-tinted shadow. Cards appear to float slightly above the `#F6F5F2` background, guiding the operator's eye to primary interactive workspaces.
* **Component Borders:** Solid `1px` `#E5E3DF` borders on all metric components to maintain structured alignment.

---

### UI Components Specifications

#### 1. Metric Cards (KPI Cards)
Unlike default Streamlit cards, FactoryLens KPI cards use custom CSS to create a flat, structured grid:
* **Background:** Solid `#FFFFFF`
* **Accent Strip:** A left-aligned vertical `4px` colored border representing status (`#1C7A54` for optimal, `#B83E3E` for alarms).
* **Padding:** `16px` all sides.
* **Layout:** Top label, middle large number, bottom micro-data trend (e.g., standard deviation change over last shift).

#### 2. Buttons (Actions)
* **Primary Action:** Solid Gunmetal (`#2C3539`), white text. Used for critical system interactions (e.g., "Export Diagnostic Log").
* **Secondary / Navigation Action:** Outline style. `#E5E3DF` border, dark text, white background. Understated styling for everyday actions like "Return to Fleet view."
* **Status Badges:** Small pills with 10% opacity backgrounds matching their alert states (e.g., an alarm badge will have `#B83E3E` text with `#B83E3E1A` background) to ensure legible contrast.

---

## 2. Executive Dashboard Wireframe (Module 2)
*Purpose: Provide plant managers and operational directors with immediate answers to: **"How is the factory floor performing right now?"***

```
+---------------------------------------------------------------------------------------------------+
| [FactoryLens Logo] | Fleet Health Center                           Last Sync: 2026-07-14 15:52:24 |
+---------------------------------------------------------------------------------------------------+
| SIDEBAR FILTERS       | [Fleet Overview Ribbon]                                                   |
|                       | +-----------------+  +-----------------+  +-----------------+  +-------+  |
| Line Select:          | | OEE Efficiency  |  | Active Failures |  | Avg. Tool Wear  |  | MTTR  |  |
| [X] High Quality (H)  | | 94.2%   [^ 0.4] |  | 3 / 10,000      |  | 112.4 min       |  | 42min |  |
| [X] Medium (M)        | | [Optimal (Sage)]|  | [Critical (Red)]|  | [Warning (Amber)|  | [Info]|  |
| [ ] Low (L)           | +-----------------+  +-----------------+  +-----------------+  +-------+  |
|                       +---------------------------------------------------------------------------+
| Risk Index Threshold: | [Visual Analytics Row]                                                    |
| (Slide Control)       | +------------------------------------+  +-------------------------------+ |
| (0.80) [============] | | Plotly: Failure Distribution       |  | Plotly: Risk Outliers Scatter | |
|                       | | Bar Chart (State colors by type)   |  | Torque vs. Speed coordinates  | |
| Rapid Reset:          | |                                    |  | (Hover to reveal ID)          | |
| [ Clear Filters ]     | +------------------------------------+  +-------------------------------+ |
|                       +---------------------------------------------------------------------------+
| Active Operations:    | [Factory Floor Monitor Console - AgGrid]                                  |
| [X] Active Runs Only  | +------------+-------------+--------------+------------+----------------+ |
|                       | | Asset ID   | Class       | Active Alarm | OEE Impact | Action         | |
|                       | +------------+-------------+--------------+------------+----------------+ |
|                       | | L47181     | Low (L)     | Overstrain   | High ($)   | [Investigate]  | |
|                       | | M14860     | Medium (M)  | None         | Nominal    | [Investigate]  | |
|                       | +------------+-------------+--------------+------------+----------------+ |
|                       +---------------------------------------------------------------------------+
|                       | [Executive Insights Panel]                                                |
|                       | - Financial Risk: 2 Assets operating outside envelope (Est. Loss: $2,400) |
|                       | - Recommendation: Scheduled tool swap for H class machines on Line 2.     |
+---------------------------------------------------------------------------------------------------+
| Enterprise Footprint | FactoryLens v1.0 | Connected to SCADA Node 4                             |
+---------------------------------------------------------------------------------------------------+
```

### Wireframe Section Architecture & Purpose
* **Fleet Overview Ribbon (KPIs):** Instant operational health pulse. Shows overall efficiency alongside negative indicators (failures) and degradation indexes (avg wear).
* **Failure Distribution Chart (Left Chart):** Groups the 10,000 points into failure modes. Helps engineers identify if the plant is facing systemic design issues (e.g., thermal issues) rather than random wear.
* **Risk Outliers Scatter (Right Chart):** Plots physical engine dimensions (Speed vs. Torque). The normal operation points are rendered in light beige, while outliers appear in bold amber or red, highlighting assets drifting from spec.
* **Factory Floor Monitor Console (AgGrid):** The core operating table. Sorted by risk profile so degrading assets float to the top. The Action column features a clean navigation link that redirects to Module 3 with that specific ID pre-loaded.
* **Executive Insights Panel:** A clean text card that translates complex telemetry patterns into simple business insights (OEE impact, financial risk calculations, and immediate maintenance recommendations).

---

## 3. Machine Explorer Wireframe (Module 3)
*Purpose: Provide field technicians and reliability engineers with answers to: **"What is failing on this specific machine, and how do we resolve it?"***

```
+---------------------------------------------------------------------------------------------------+
| [FactoryLens Logo] | Asset Diagnostic Workspace | Active Asset: [ L47181 ]  [Go to Fleet View]    |
+---------------------------------------------------------------------------------------------------+
| SEARCH & LOAD         | [Asset Profile Summary]                                                   |
|                       | +-----------------------------------------------------------------------+ |
| Find Asset ID:        | | Asset ID: L47181 | Class: Low Quality | Lifecycle Status: CRITICAL    | |
| [ L47181           Q] | | Serial Registration: L-47181-2020  | Installation Date: 2024-03-12     | |
|                       | +-----------------------------------------------------------------------+ |
| Asset Details:        +---------------------------------------------------------------------------+
| Manufacturer: Type L  | [Real-Time Sensor Indicators]                                             |
| Operating Hours: 1420 | +-----------------+  +-----------------+  +-----------------+  +-------+  |
| Next Inspection: 7d   | | Air Temp (K)    |  | Process Temp (K)|  | Torque (Nm)     |  | RPM   |  |
|                       | | 298.1 [Safe]    |  | 308.6 [Elevated]|  | 68.2 [Alert]    |  | 1410  |  |
| System Links:         | | (Normal: 298)   |  | (Normal: 308)   |  | (Threshold: 65) |  | (Norm)|  |
| [ View SCADA Tag ]    | +-----------------+  +-----------------+  +-----------------+  +-------+  |
| [ Access Parts Book ] | +-------------------------------------------------------------------------+
|                       | [Telemetry Correlation Workspace]                                         |
|                       | +------------------------------------+  +-------------------------------+ |
|                       | | Plotly: Speed vs Torque Envelope  |  | Plotly: Process Temp Trace    | |
|                       | | (Nominal Box vs. Current Value)    |  | 50-cycle history timeline     | |
|                       | +------------------------------------+  +-------------------------------+ |
|                       +---------------------------------------------------------------------------+
|                       | [Diagnostic Root Cause Check]                                             |
|                       | [!] HEAT DISSIPATION: Triggered due to Process-Air temperature delta.     |
|                       | [ ] OVERSTRAIN: High wear (>180 min) combined with high torque.           |
|                       | +-----------------------------------------------------------------------+ |
|                       | [Maintenance Action Panel]                                                |
|                       | Action Log: [ Spindle replaced, checked thermocouple calibration.    ] |
|                       | Safety Check: [X] Field intervention protocol followed.                  |
|                       |               [ Submit Maintenance Record ]                               |
+---------------------------------------------------------------------------------------------------+
| Enterprise Footprint | Asset L47181 Diagnostics | Operator Signature Required                     |
+---------------------------------------------------------------------------------------------------+
```

### Integration & Navigation Links
* **Direct Deep-Linking:** If the user arrives here via an active redirect link in Module 2, the search bar automatically fills with `L47181` and loads its parameters, bypassing the manual search step.
* **Back-Link Context:** The "Go to Fleet View" navigation button carries the user back to Module 2 while maintaining their previously selected sidebar filter values, preventing redundant screen configuration.
* **Direct Action Hooks:** Provides secondary out-of-app shortcuts ("View SCADA Tag", "Access Parts Book") to connect physical inspection workflows with inventory systems.

---

## 4. Grid Layout & Spacing Rules

To maintain high density without creating a cluttered screen, FactoryLens follows strict visual alignment rules:

```
+---------------------------------------------------------------------+
| Col 1 (25% Sidebar) | Col 2 (75% Main Content Workspace)            |
|                     | +-------------------------------------------+ |
|                     | | Metric 1 (25%) | Metric 2 (25%) | etc...  | |
|                     | +-------------------------------------------+ |
|                     | | Double Plotly Workspace                   | |
|                     | | +-------------------+ +-----------------+ | |
|                     | | | Plotly 1 (50%)    | | Plotly 2 (50%)  | | |
|                     | | +-------------------+ +-----------------+ | |
|                     | +-------------------------------------------+ |
|                     | | AgGrid Data Table (100% Span)             | |
|                     | +-------------------------------------------+ |
+---------------------------------------------------------------------+
```

### Grid Details
* **Sidebar to Main Ratio:** Sidebar uses `25%` of screen width; Main workspace uses `75%`. If the sidebar is collapsed, the main content automatically scales to `100%`.
* **Standard Padding:** Clean layout margins of `24px` around primary canvases. Cards use a consistent `16px` inner padding.
* **Alignment Rules:** All widget controls (select boxes, text searches) are left-aligned with text baselines. Plotly charts are configured to fill 100% of their parent containers to prevent awkward blank margins.
* **Responsive Breakdowns:** If the viewport width drops below `992px` (typical of a tablet orientation), the system stacks columns vertically. This ensures field engineers can read metrics on mobile screens without horizontal scrolling.

---

## 5. Plotly Design Guidelines

To make Plotly charts blend seamlessly into our light theme instead of looking like generic exports, they must use the following configuration styles:

```
Chart Background:   Transparent (plotly_white template base)
Plot Area Fill:     #FFFFFF (pure surface nesting)
Grid Line Styling:  1px width, dotted stroke, color: #E5E3DF
Axis Text Style:    11px, Segoe UI, color: #8C7D70
Hover Label Box:    Font: Segoe UI, bg: #2C3539, text: #FFFFFF, border: None
Palette mapping:    Normal -> #1C7A54 | Alarm -> #B83E3E | Secondary -> #8C7D70
```

### Layout Settings:
```python
# Conceptual dictionary settings for developers
layout = {
    "margin": dict(l=40, r=20, t=40, b=40),
    "hovermode": "closest",
    "xaxis": dict(showgrid=True, gridcolor="#E5E3DF", linecolor="#E5E3DF"),
    "yaxis": dict(showgrid=True, gridcolor="#E5E3DF", linecolor="#E5E3DF"),
    "plot_bgcolor": "rgba(0,0,0,0)",
    "paper_bgcolor": "rgba(0,0,0,0)"
}
```

* **Interactive Elements:** Tooltip titles show only the specific Asset ID and primary metric, hiding cluttered layout telemetry.
* **Hover Box:** A clean dark charcoal tooltip (`#2C3539`) contrast-checks nicely against the warm concrete light canvas.
* **Color Rules:** Do not use default rainbow color bands. If a chart plots tool wear over time, map the color scale from grey (`#8C7D70`) to warn-orange (`#D47A2A`), shifting to rust-red (`#B83E3E`) as it approaches the critical threshold.

---

## 6. Micro Interactions & CSS Polish

Streamlit is built on React web views, allowing developers to inject custom CSS overrides. We use these subtle style enhancements to polish the app:

### 1. Highlight-on-Hover for Cards
Metric Cards and AgGrid rows feature a smooth box-shadow transition. When hovered, the shadow deepens slightly, and the card moves 1px upward, indicating that it is interactive.
* **CSS Effect:** `transition: transform 0.2s ease, box-shadow 0.2s ease;`

### 2. Status Light Pulsing
For assets in a "Critical" state, the warning status light features a slow pulsing transparency animation to draw attention without being loud or distracting.
* **CSS Effect:** An infinite pulse keyframe changing the indicator opacity between `0.4` and `1.0`.

### 3. AgGrid Cell Focus
Selecting a cell in the AgGrid table highlights the active row with a warm concrete shade (`#F6F5F2`) and adds a thin gunmetal border (`#2C3539`), mirroring the focus indicator of enterprise spreadsheet apps.

---

## 7. Visual Hierarchy (The Scanning Rule)

Operators must be able to understand health profiles instantly during emergency situations. We structure the screen hierarchy to follow a strict time-based scanning path:

```
[0-3 SECONDS]  ==> Scan Top Alert Indicators (OEE & Active Failures Count)
                   Target: Is anything red?
                       │
                       ▼
[3-10 SECONDS] ==> Scan Outlier Points in Plotly Scatter & top AgGrid rows
                   Target: Which specific assets are causing the alarm?
                       │
                       ▼
[10-30 SECONDS]==> Drill down to Machine Explorer, examine sensor gauges
                   Target: What is the Process Temp and Torque warning gap?
```

---

## 8. UX Review & Alignment Points

Before development begins, the product team highlights these design decisions to align development tasks:

* **AgGrid Layout vs Streamlit Native Tables:** Avoid using native `st.dataframe` for primary consoles. It lacks fast column filtering, server-side pagination, and row-level CSS highlights. Using `streamlit-aggrid` ensures a responsive, Excel-like operational environment.
* **URL Syncing Overhead:** While deep-linking between pages is highly beneficial, checking query parameters too often can trigger redundant Streamlit runs. Developers should handle query parameter reads only during script initialization to maintain fast page load times.
* **Form Action Safety:** When sub-system controls are triggered (such as submitting repair records), the button must remain inactive until the "Field intervention protocol followed" verification checkbox is checked, preventing accidental database writes.
* **Visual Polish Check:** Ensure all Plotly charts hide default control panels (like zoom/pan toolbars) unless explicitly hovered over. This maintains a clean dashboard design and prevents visual clutter.
