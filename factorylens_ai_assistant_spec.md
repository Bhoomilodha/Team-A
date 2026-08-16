# FactoryLens – Module 4: AI Maintenance Assistant
## Product Specification & Architecture Blueprint
**Document Status:** Architecture Freeze (Production Ready)  
**Author:** Principal AI Solutions Architect & Lead Systems Engineer

---

## 1. Purpose of the AI Maintenance Assistant

While the dashboard provides raw numerical data and simple rule-based thresholds, it relies on human operators to manually correlate different physical variables to diagnose complex mechanical fatigue.

### The Problem it Solves:
In a high-pressure manufacturing environment, a maintenance engineer stands next to a machine with a thermal warning. They can see torque, speed, and temperatures, but translating these numbers into a specific physical cause (such as bearing friction vs. tool wear friction) and identifying the correct safety precautions requires significant time, experience, and reference manuals.

### Why AI is Required:
The existing dashboard highlights *what* is happening (e.g., thermal alert triggered). The AI Maintenance Assistant explains *why* it is happening and *how* to resolve it. 
Instead of requiring engineers to read raw logs, the AI acts as a translation layer:
* **Bivariate Correlation**: Understands how torque and rotational speed interact under varying tool wear conditions.
* **Contextual Safety Protocols**: Cross-references active fault states (such as power failure risks) with safety instructions.
* **Text Summarization**: Converts complex sensor patterns into a structured maintenance brief that can be read on-site in under 30 seconds.

---

## 2. Integrated User Workflow

The AI Maintenance Assistant is integrated into the existing user journey as a diagnostic drill-down:

```
[Module 2: Executive Dashboard]
   │
   ▼ (Operator detects a warning on a specific row in the AgGrid console)
[Row Double-Click / Investigate Link]
   │
   ▼ (Deep-link redirects to explorer page using URL query params '?machine_id=X')
[Module 3: Machine Explorer]
   │
   ▼ (Telemetry panel loads live data; Operator clicks "Generate AI Diagnostic Brief")
[AI Inference Execution (Local LLM / API call)]
   │
   ▼ (Data payload compiled and formatted into prompt template)
[Structured Diagnostic Brief Panel]
   │
   └───► Executive Summary (Asset state and risk overview)
   └───► Telemetry Correlation (Sensor relationship analysis)
   └───► Recommended Interventions (Step-by-step physical actions)
   └───► Safety Directive (LOTO protocols and PPE guidelines)
```

---

## 3. Telemetry Input Data Payload

To prevent hallucination, the data payload sent to the LLM is restricted to the variables in the active session. The model must not receive any external or synthetic inputs.

| Variable Name (Dataframe Column) | Technical Context | Description |
| :--- | :--- | :--- |
| `product_id` | Identifiers | The unique asset tag (e.g., L47181, M14860). |
| `type_desc` | Metadata | Hardware Class: Low (L), Medium (M), or High (H) quality. |
| `air_temp` | Telemetry | Ambient air temperature surrounding the machine (Kelvin). |
| `process_temp` | Telemetry | Operating temperature of the tool spindle (Kelvin). |
| `rpm` | Telemetry | Rotational speed of the motor spindle (RPM). |
| `torque` | Telemetry | Dynamic torque resistance load (Nm). |
| `tool_wear` | Telemetry | Cumulative wear time of the active tool bit (minutes). |
| `failure` | Alarm Status | Master binary flag indicating if the machine is shut down (0/1). |
| `twf`, `hdf`, `pwf`, `osf`, `rnf` | Alarm Status | Discrete binary indicators for specific failure modes. |
| `risk_score` | Calculated Heuristics| Dynamic risk score percentage calculated from sensor limits. |
| `health_score` | Calculated Heuristics| Dynamic health score percentage (0-100) calculated locally. |
| `status` | State Labels | The current categorization state (OPTIMAL, WARNING, CRITICAL). |

---

## 4. AI Functional Responsibilities (Scope of Action)

The AI Maintenance Assistant is designed for diagnostics and safety checks. It is responsible for:

1. **Contextual Translation**: Converting numerical sensor offsets (e.g., a process temperature delta of 8.2 K at 2,600 RPM) into plain-English descriptions (e.g., "spindle overheating due to high-speed run profiles").
2. **Dynamic Risk Explanation**: Detailing the physical mechanics of warning indicators (such as explaining why a high tool-wear score combined with high torque points to overstrain).
3. **Drafting Action Lists**: Formulating standard maintenance recommendations (e.g., spindle cleaning, tool swaps, or lubricant replenishment) based on active variables.
4. **Safety Guidance**: Extracting correct safety procedures (such as Lock Out Tag Out [LOTO] steps) based on the active failure mode.

---

## 5. AI Limitations & Guardrails (Prohibitive Rules)

To ensure safety on the factory floor, the AI must operate within strict boundaries:

1. **No Out-of-Scope Diagnostics**: The AI must not assume mechanical issues that are not supported by the input telemetry (such as guessing an internal electrical short unless a Power Failure [PWF] flag is active).
2. **No Scheduling Actions**: The AI must not create or schedule work orders or edit the asset database. All actions are advisory.
3. **No Safety Sign-Off**: The AI must not certify a machine as safe for operation. The final sign-off is the sole responsibility of the certified technician on-site.
4. **No Time-to-Failure Predictions**: The AI must not guess a precise countdown to failure (e.g., stating "spindle will break in 42 minutes"). It should only state risk levels (Low, Medium, High).
5. **No Prompt Leakage / Chat Conversational Tone**: The assistant must not output friendly opening remarks, conversational chatter, or user-facing greetings. It should render only the structured report.

---

## 6. Output Specification: Structured Brief Blueprint

The AI report uses a structured layout designed for quick scanning:

### Section 1: Executive Diagnostic Summary
* **Purpose**: Provide the on-shift supervisor with an instant overview of the asset's health.
* **Information Displayed**: Active state summary, OEE loss rate details, and the primary reason for the warning.
* **Usability Rationale**: Allows the supervisor to evaluate production impacts in under 5 seconds.

### Section 2: Sensor Telemetry Correlation
* **Purpose**: Explain the physical relationship between the active telemetry variables.
* **Information Displayed**: Description of how motor speed (RPM) is tracking against load (Torque), and how the temperature delta is responding.
* **Usability Rationale**: Helps engineers determine if high temperatures are caused by high-speed run profiles or physical friction.

### Section 3: Recommended Interventions
* **Purpose**: Provide the maintenance team with a structured, step-by-step action plan.
* **Information Displayed**: Clear troubleshooting steps, including inspection points and recommended part swaps.
* **Usability Rationale**: Saves diagnostic time by providing a prioritized checklist of checks.

### Section 4: Safety & Compliance Directives
* **Purpose**: Ensure compliance with safety standards before physical work begins.
* **Information Displayed**: Specific PPE requirements, lockout instructions (LOTO), and hot-work permits if thermal levels are high.
* **Usability Rationale**: Minimizes workplace accidents by showing safety directives before the technician begins repairs.

---

## 7. Enterprise Design Decisions: Structured Report vs. Chat

FactoryLens deliberately uses a **structured diagnostic report** instead of a conversational chat assistant:

* **High Scanning Speed**: In a noisy environment, reading a structured report with clear headers is much faster than typing prompts and reading long chat histories.
* **Elimination of Prompt Engineering**: Factory technicians do not need training in prompt design. The report generates automatically when they click "Diagnose."
* **Consistent Audit Trail**: Structured sections can be exported as PDFs and attached directly to standard work orders (such as SAP PM or IBM Maximo), which is difficult to do with conversational chat transcripts.
* **Lower Hallucination Risk**: Restricting the model output to markdown keys prevents it from generating creative or unsupported text.
* **Predictable Token Usage**: The token length remains consistent, keeping processing times and costs predictable.

---

## 8. Future Scalability Integration Paths

The architecture is designed to scale without requiring changes to the core presentation layers:

* **Live IoT Integration**: The dataset loader (`load_data()`) can be updated to pull data from a Kafka topic or an MQTT broker instead of the static CSV. The explorer view will automatically display these live streams.
* **SCADA Node Expansion**: The payload mapping accommodates additional columns (such as vibration indexes or voltage limits) by simply updating the data config dictionary.
* **Predictive Models**: Advanced forecasting models (e.g., remaining useful life) can run as a background service, writing values to a custom database column. The AI assistant can then read this column without changes to the app interface.
* **Cloud Scaling**: The inference engine can be switched from a local LLM (Ollama running on the local host) to a cloud endpoint (such as Google Vertex AI) by simply changing the host URL in the API caller.

---

## 9. Final AI Diagnostic Workflow Diagram

```mermaid
graph TD
    %% 1. User Entry and Navigation
    SubGraph_1[1. NAVIGATION FLOW]
    M2[Module 2: Fleet Dashboard] -->|Click row| M3[Module 3: Machine Explorer]
    M3 -->|Click 'Diagnose'| Trigger[Trigger Diagnostic Event]
    
    %% 2. Data Packaging
    SubGraph_2[2. DATA PACKAGING]
    Trigger -->|1. Read active dataframe row| DataFetch[Fetch Row Data]
    DataFetch -->|2. Serialize telemetry variables| PayloadGen[Assemble JSON Payload]
    
    %% 3. Prompt Engineering
    SubGraph_3[3. INFERENCE PIPELINE]
    PayloadGen -->|3. Inject variables into template| PromptWrap[Assemble System Prompt]
    PromptWrap -->|4. Post HTTP request| LLM[Local Inference Engine: Ollama / Cloud API]
    
    %% 4. Response Parsing
    SubGraph_4[4. DISPLAY LAYER]
    LLM -->|5. Return structured markdown| Parser[Validate Markdown Schema]
    Parser -->|6. Render in UI| VisualBrief[Structured Diagnostic Report Panel]
    
    classDef default fill:#F6F5F2,stroke:#E5E3DF,stroke-width:1px,color:#2C3539;
    classDef highlight fill:#FFFFFF,stroke:#2C3539,stroke-width:2px,color:#2C3539;
    class M2,M3,VisualBrief highlight;
```
