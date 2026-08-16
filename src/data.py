import pandas as pd
import numpy as np
import streamlit as st
import os

# Application constants
DATASET_PATH = "ai4i2020_ PROJECT DS.csv"

# Global machine limits and standard values
NOMINAL_TORQUE = 40.0
MAX_TORQUE_LIMIT = 65.0
MIN_TORQUE_LIMIT = 15.0
CRITICAL_TEMP_DIFF = 8.6
TOOL_WEAR_LIMIT = 200.0
NOMINAL_RPM = 1500.0

@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    """
    Loads the AI4I 2020 Predictive Maintenance dataset from the root workspace folder,
    normalizes columns to clean snake_case names, maps quality classes, and calculates
    vectorized performance risk indexes and health metrics.
    """
    if not os.path.exists(DATASET_PATH):
        raise FileNotFoundError(f"Required dataset '{DATASET_PATH}' not found in the root workspace folder.")
        
    df = pd.read_csv(DATASET_PATH)
    
    # Normalize columns
    col_mapping = {
        'UDI': 'udi',
        'Product ID': 'product_id',
        'Type': 'type',
        'Air temperature [K]': 'air_temp',
        'Process temperature [K]': 'process_temp',
        'Rotational speed [rpm]': 'rpm',
        'Torque [Nm]': 'torque',
        'Tool wear [min]': 'tool_wear',
        'Machine failure': 'failure',
        'TWF': 'twf',
        'HDF': 'hdf',
        'PWF': 'pwf',
        'OSF': 'osf',
        'RNF': 'rnf'
    }
    df = df.rename(columns=col_mapping)
    
    # Map raw types to descriptive categories
    type_mapping = {
        'L': 'Low Quality (L)',
        'M': 'Medium Quality (M)',
        'H': 'High Quality (H)'
    }
    df['type_desc'] = df['type'].map(type_mapping)
    
    # Calculate derived non-ML metrics vectorially
    df['temp_diff'] = df['process_temp'] - df['air_temp']
    
    # Risk Score calculation
    t_diff_ratio = (df['temp_diff'] / CRITICAL_TEMP_DIFF).clip(0, 1)
    torque_ratio = ((df['torque'] - NOMINAL_TORQUE).abs() / (MAX_TORQUE_LIMIT - NOMINAL_TORQUE)).clip(0, 1)
    wear_ratio = (df['tool_wear'] / TOOL_WEAR_LIMIT).clip(0, 1)
    
    # Combined weighted risk score (0-100%)
    df['risk_score'] = (0.35 * t_diff_ratio + 0.35 * torque_ratio + 0.30 * wear_ratio) * 100
    df['risk_score'] = df['risk_score'].round(1)
    
    
    # Assign discrete status labels
    conditions = [
        (df['failure'] == 1),
        (df['risk_score'] >= 70.0) | (df['tool_wear'] >= 180.0),
        (df['failure'] == 0) & (df['risk_score'] < 70.0)
    ]
    choices = ['CRITICAL', 'WARNING', 'OPTIMAL']
    df['status'] = np.select(conditions, choices, default='OPTIMAL')
    
    return df

def get_financial_loss_rate(machine_type: str) -> float:
    """
    Returns the estimated downtime financial loss per minute based on machine class.
    """
    if 'High' in machine_type or machine_type == 'H':
        return 150.0
    elif 'Medium' in machine_type or machine_type == 'M':
        return 90.0
    return 50.0


# -------------------------------------------------------------
# Module 4: AI Maintenance Assistant - Ollama REST Client Setup
# -------------------------------------------------------------

DIAGNOSTIC_PROMPT_TEMPLATE = """You are a Lead Mechanical Reliability Engineer and SCADA Diagnostics Director specializing in rotating machinery.
Evaluate the following asset telemetry data and generate a structured engineering diagnostic report.

### OPERATIONAL INSTRUCTIONS & GUARDRAILS
1. Base all observations and recommendations strictly on the provided dataset variables.
2. Do not assume or invent mechanical parameters (e.g., vibration, electrical current) not listed in the telemetry payload.
3. If any sensor values are missing or incomplete, explicitly state: "DIAGNOSTIC LIMITATION: [Sensor Name] telemetry offline."
4. Never suggest that the machine is certified as safe for operation. All recommendations are advisory.
5. Do not include any introductory or concluding text (e.g., "Here is the report..."). Start directly with the first header.

### PHYSICAL PARAMETER MAPPINGS
* Nominal Spindle Speed: 1,500 RPM. (Speed above 1,800 RPM is considered elevated).
* Dynamic Torque Range: 15.0 to 65.0 Nm. (Torque above 50.0 Nm indicates high physical drag).
* Critical Process Delta: Process Temperature - Air Temperature. (A delta above 8.6 K indicates poor thermal dissipation).
* Tool Wear Limit: 200 minutes. (Wear above 180 minutes indicates high risk of tool breakage).

### ACTIVE TELEMETRY PAYLOAD
* Asset ID: {product_id}
* Hardware Class: {type_desc}
* Ambient Air Temp: {air_temp} K
* Spindle Process Temp: {process_temp} K
* Rotational Speed: {rpm} RPM
* Spindle Torque: {torque} Nm
* Cumulative Tool Wear: {tool_wear} minutes
* Master Alarm Status: {failure_status}
* Specific Fault Codes: TWF={twf}, HDF={hdf}, PWF={pwf}, OSF={osf}, RNF={rnf}
* Local Risk Index: {risk_score}%
* Local Health Score: {health_score}%

### OUTPUT REPORT SPECIFICATION
Format your output exactly as shown below, using standard Markdown. Do not add or modify headers.

# DIAGNOSTIC BRIEF: {product_id}

### 1. EXECUTIVE SUMMARY
Provide a brief, 2-sentence summary of the machine's current state and its immediate operational status.

### 2. PHYSICAL ANOMALY ANALYSIS
Describe the active sensor readings. Explain how speed, torque, and temperature are interacting, and note any values that exceed nominal limits.

### 3. ROOT CAUSE ANALYSIS
Based on the fault codes and sensor readings, identify the likely physical cause of the warning (e.g., tool wear, bearing friction, or thermal stress).

### 4. MAINTENANCE RECOMMENDATIONS
Provide a numbered list of specific maintenance actions (e.g., spindle inspection, tool bit replacement, or cooling system cleaning).

### 5. SAFETY DIRECTIVES
Specify the safety steps required before work begins (e.g., LOTO procedures, PPE requirements, or cooldown periods)."""


STANDARD_OLLAMA_MODEL = "llama3.2"


def get_available_ollama_model(preferred_model: str = STANDARD_OLLAMA_MODEL) -> str:
    """
    Queries local Ollama tags API and validates that the standardized llama3.2 model tag is active.
    Returns the exact tag name registered in Ollama's local manifest.
    """
    import requests
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=2)
        if r.status_code == 200:
            models_info = r.json()
            models_list = [m["name"] for m in models_info.get("models", [])]
            
            # 1. Exact string match
            if preferred_model in models_list:
                return preferred_model
                
            # 2. Match exact model tag prefix (e.g., "llama3.2" matches "llama3.2:latest")
            for m in models_list:
                if m.startswith(preferred_model + ":") or m.split(":")[0] == preferred_model:
                    return m
                    
            # 3. Return first available model if preferred model tag is not found
            if models_list:
                return models_list[0]
    except Exception:
        pass
    return preferred_model


def fetch_diagnostic_brief(sensor_data: dict, model_name: str = STANDARD_OLLAMA_MODEL) -> str:
    """
    Sends the serialized asset data to a local Ollama service, executing
    the system prompt designed in Phase 3. Handles connection errors,
    timeouts, missing model responses, and returns formatted markdown.
    """
    import requests
    import json
    
    # 1. Resolve active Ollama model based on local tags
    active_model = get_available_ollama_model(model_name)
    
    # 2. Format system prompt
    prompt = DIAGNOSTIC_PROMPT_TEMPLATE.format(
        product_id=sensor_data.get("product_id", "N/A"),
        type_desc=sensor_data.get("type_desc", "N/A"),
        air_temp=f"{sensor_data.get('air_temp', 0.0):.1f}",
        process_temp=f"{sensor_data.get('process_temp', 0.0):.1f}",
        rpm=f"{int(sensor_data.get('rpm', 0.0))}",
        torque=f"{sensor_data.get('torque', 0.0):.1f}",
        tool_wear=f"{int(sensor_data.get('tool_wear', 0.0))}",
        failure_status="CRITICAL FAULT ACTIVE" if sensor_data.get("failure", 0) == 1 else "NOMINAL OPERATION RUNNING",
        twf=sensor_data.get("twf", 0),
        hdf=sensor_data.get("hdf", 0),
        pwf=sensor_data.get("pwf", 0),
        osf=sensor_data.get("osf", 0),
        rnf=sensor_data.get("rnf", 0),
        risk_score=sensor_data.get("risk_score", 0.0),
        health_score=sensor_data.get("health_score", 0.0)
    )
    
    payload = {
        "model": active_model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.15
        }
    }
    
    url = "http://localhost:11434/api/generate"
    try:
        r = requests.post(url, json=payload, timeout=300)
        if r.status_code == 200:
            result = r.json()
            response_text = result.get("response", "").strip()
            if response_text:
                return response_text
            return "ERROR: Empty response returned from local LLM inference engine."
            
        elif r.status_code == 404:
            return f"ERROR: Selected LLM model '{active_model}' is not available on local Ollama service. Please run 'ollama pull {active_model}' in your terminal."
            
        else:
            return f"ERROR: Ollama server returned status code {r.status_code}. Response: {r.text}"
            
    except requests.exceptions.Timeout:
        return "ERROR: Inference request timed out after 300 seconds. The local LLM engine is experiencing heavy workload. Please retry shortly."
        
    except requests.exceptions.ConnectionError:
        return "ERROR: Could not establish connection to local Ollama service. Verify that Ollama is installed and running on http://localhost:11434."
        
    except Exception as e:
        return f"ERROR: Diagnostic engine execution failed: {str(e)}"


DB_PATH = "maintenance_work_orders.db"


def init_db():
    """
    Initializes the SQLite database and creates the work_orders, preventive_schedules,
    and maintenance_history tables if they don't exist.
    """
    import sqlite3
    from datetime import datetime, timedelta
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS work_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id TEXT NOT NULL,
            issue_type TEXT NOT NULL,
            priority TEXT NOT NULL,
            assignee TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            description TEXT NOT NULL,
            created_at TEXT NOT NULL,
            target_date TEXT NOT NULL
        )
    """)
    conn.commit()
    
    # Migrate database: add schedule_id to work_orders if missing
    try:
        cursor.execute("ALTER TABLE work_orders ADD COLUMN schedule_id INTEGER")
        conn.commit()
    except sqlite3.OperationalError:
        # Column already exists
        pass

    # Create preventive_schedules Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS preventive_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            machine_id TEXT NOT NULL,
            machine_type TEXT NOT NULL,
            category TEXT NOT NULL,
            frequency TEXT NOT NULL,
            technician TEXT NOT NULL,
            department TEXT NOT NULL,
            contact TEXT NOT NULL,
            next_date TEXT NOT NULL,
            duration INTEGER NOT NULL,
            priority TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Scheduled',
            checklist TEXT NOT NULL DEFAULT '',
            checklist_states TEXT NOT NULL DEFAULT ''
        )
    """)
    conn.commit()

    # Create maintenance_history Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS maintenance_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            machine_id TEXT NOT NULL,
            maintenance_date TEXT NOT NULL,
            technician TEXT NOT NULL,
            duration INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'Completed',
            work_performed TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT ''
        )
    """)
    conn.commit()
    
    # Check if work_orders table is empty to insert initial seed data
    cursor.execute("SELECT COUNT(*) FROM work_orders")
    if cursor.fetchone()[0] == 0:
        now = datetime.now()
        seed_data = [
            (
                "L47181", 
                "Heat Dissipation Failure (HDF)", 
                "High", 
                "Sarah Jenkins", 
                "In Progress", 
                "Spindle temperature exceeded limits. Clean thermal dissipation vents and check coolant level.", 
                (now - timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S"),
                (now + timedelta(days=2)).strftime("%Y-%m-%d")
            ),
            (
                "M14860", 
                "Tool Wear Failure (TWF)", 
                "Critical", 
                "David Miller", 
                "Open", 
                "Tool wear limit reached (189 mins). Schedule immediate cutter replacement and run calibration cycle.", 
                now.strftime("%Y-%m-%d %H:%M:%S"),
                (now + timedelta(days=1)).strftime("%Y-%m-%d")
            ),
            (
                "H29400", 
                "General Maintenance", 
                "Low", 
                "Alex Rivera", 
                "Completed", 
                "Routine 100-hour mechanical inspection. Lubricate spindle bearings and check drive belt tension.", 
                (now - timedelta(days=5)).strftime("%Y-%m-%d %H:%M:%S"),
                (now - timedelta(days=3)).strftime("%Y-%m-%d")
            )
        ]
        cursor.executemany("""
            INSERT INTO work_orders (product_id, issue_type, priority, assignee, status, description, created_at, target_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_data)
        conn.commit()

    # Seed preventive_schedules Table if empty
    cursor.execute("SELECT COUNT(*) FROM preventive_schedules")
    if cursor.fetchone()[0] == 0:
        today = datetime.now()
        seed_schedules = [
            (
                "M14860", "Medium Quality (M)", "Tool Wear Failure (TWF)", "Weekly",
                "David Miller", "Electrical", "+1-555-0189", today.strftime("%Y-%m-%d"), 60, "High", "Scheduled",
                "Inspect spindle alignment,Verify tool wear sensors,Calibrate feed speed,Run dry cycle,Record speed variance",
                "0,0,0,0,0"
            ),
            (
                "L47181", "Low Quality (L)", "Heat Dissipation Failure (HDF)", "Monthly",
                "Sarah Jenkins", "Machining", "+1-555-0144", (today + timedelta(days=2)).strftime("%Y-%m-%d"), 45, "Medium", "Scheduled",
                "Check coolant level,Clean process vents,Verify process temperature delta,Safety valve test",
                "0,0,0,0"
            ),
            (
                "H29400", "High Quality (H)", "General Maintenance Inspection", "Quarterly",
                "Alex Rivera", "Machining", "+1-555-0122", (today + timedelta(days=10)).strftime("%Y-%m-%d"), 90, "Low", "Scheduled",
                "Lubricate spindle bearings,Inspect drive belt alignment,Verify torque curves under load,Clean carriage tracks",
                "0,0,0,0"
            ),
            (
                "H29424", "High Quality (H)", "Random Failure (RNF)", "Daily",
                "John Doe", "Machining", "+1-555-0115", (today - timedelta(days=1)).strftime("%Y-%m-%d"), 30, "Critical", "Overdue",
                "Inspect emergency stop buttons,Check wire harness connections,Verify SCADA alert relay,Test grounding safety",
                "0,0,0,0"
            )
        ]
        cursor.executemany("""
            INSERT INTO preventive_schedules (machine_id, machine_type, category, frequency, technician, department, contact, next_date, duration, priority, status, checklist, checklist_states)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_schedules)
        conn.commit()

    # Seed maintenance_history Table if empty
    cursor.execute("SELECT COUNT(*) FROM maintenance_history")
    if cursor.fetchone()[0] == 0:
        today = datetime.now()
        seed_history = [
            ("L47181", (today - timedelta(days=15)).strftime("%Y-%m-%d"), "Sarah Jenkins", 45, "Completed", "Completed monthly spindle cooling sweep. Purged old coolant, cleaned filter elements, and verified temperature sensors are running nominal.", "No further actions needed. Standard monthly maintenance."),
            ("M14860", (today - timedelta(days=8)).strftime("%Y-%m-%d"), "David Miller", 60, "Completed", "Weekly spindle calibration complete. Reset tool wear offset index, checked drive belt concentricity, and logged nominal power yields.", "Vibration indicators nominal.")
        ]
        cursor.executemany("""
            INSERT INTO maintenance_history (machine_id, maintenance_date, technician, duration, status, work_performed, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, seed_history)
        conn.commit()
        
    conn.close()


def get_work_orders() -> pd.DataFrame:
    """
    Retrieves all work orders from the SQLite database as a pandas DataFrame.
    """
    import sqlite3
    init_db()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM work_orders ORDER BY id DESC", conn)
    conn.close()
    return df


def create_work_order(product_id: str, issue_type: str, priority: str, assignee: str, status: str, description: str, target_date: str, schedule_id: int = None):
    """
    Creates a new maintenance work order and returns the generated ticket ID.
    """
    import sqlite3
    from datetime import datetime
    init_db()
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT INTO work_orders (product_id, issue_type, priority, assignee, status, description, created_at, target_date, schedule_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (product_id, issue_type, priority, assignee, status, description, created_at, target_date, schedule_id))
        conn.commit()
        last_id = cursor.lastrowid
        conn.close()
        return last_id
    except Exception:
        return None



def update_work_order_status(order_id: int, new_status: str) -> bool:
    """
    Updates the status of an existing work order.
    """
    import sqlite3
    init_db()
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE work_orders SET status = ? WHERE id = ?", (new_status, order_id))
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


def delete_work_order(order_id: int) -> bool:
    """
    Deletes a work order from the database.
    """
    import sqlite3
    init_db()
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM work_orders WHERE id = ?", (order_id,))
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


# =========================================================================
# MODULE 7: PREVENTIVE MAINTENANCE HELPERS
# =========================================================================

def get_pm_schedules() -> pd.DataFrame:
    import sqlite3
    init_db()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM preventive_schedules ORDER BY next_date ASC", conn)
    conn.close()
    return df


def create_pm_schedule(machine_id: str, machine_type: str, category: str, frequency: str, technician: str, department: str, contact: str, next_date: str, duration: int, priority: str, status: str, checklist: str = "", checklist_states: str = ""):
    import sqlite3
    init_db()
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO preventive_schedules (machine_id, machine_type, category, frequency, technician, department, contact, next_date, duration, priority, status, checklist, checklist_states)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (machine_id, machine_type, category, frequency, technician, department, contact, next_date, duration, priority, status, checklist, checklist_states))
        conn.commit()
        last_id = cursor.lastrowid
        conn.close()
        return last_id
    except Exception:
        return None


def update_pm_schedule(schedule_id: int, machine_id: str, machine_type: str, category: str, frequency: str, technician: str, department: str, contact: str, next_date: str, duration: int, priority: str, status: str, checklist: str = "", checklist_states: str = "") -> bool:
    import sqlite3
    init_db()
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE preventive_schedules
            SET machine_id=?, machine_type=?, category=?, frequency=?, technician=?, department=?, contact=?, next_date=?, duration=?, priority=?, status=?, checklist=?, checklist_states=?
            WHERE id=?
        """, (machine_id, machine_type, category, frequency, technician, department, contact, next_date, duration, priority, status, checklist, checklist_states, schedule_id))
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


def update_pm_schedule_status(schedule_id: int, new_status: str) -> bool:
    import sqlite3
    init_db()
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("UPDATE preventive_schedules SET status = ? WHERE id = ?", (new_status, schedule_id))
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


def delete_pm_schedule(schedule_id: int) -> bool:
    import sqlite3
    init_db()
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM preventive_schedules WHERE id = ?", (schedule_id,))
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


def get_pm_history() -> pd.DataFrame:
    import sqlite3
    init_db()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM maintenance_history ORDER BY id DESC", conn)
    conn.close()
    return df


def log_maintenance_completion(machine_id: str, maintenance_date: str, technician: str, duration: int, status: str, work_performed: str, notes: str) -> bool:
    import sqlite3
    init_db()
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO maintenance_history (machine_id, maintenance_date, technician, duration, status, work_performed, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (machine_id, maintenance_date, technician, duration, status, work_performed, notes))
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


def complete_pm_schedule_task(schedule_id: int, notes: str = "", work_performed: str = "") -> bool:
    import sqlite3
    from datetime import datetime, timedelta
    init_db()
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT machine_id, technician, duration, frequency, next_date, category FROM preventive_schedules WHERE id = ?", (schedule_id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return False
        
        machine_id, technician, duration, frequency, next_date, category = row
        today_str = datetime.now().strftime("%Y-%m-%d")
        
        # 1. Log to history
        work_desc = work_performed if work_performed else f"Completed scheduled {frequency.lower()} {category.lower()} maintenance."
        cursor.execute("""
            INSERT INTO maintenance_history (machine_id, maintenance_date, technician, duration, status, work_performed, notes)
            VALUES (?, ?, ?, ?, 'Completed', ?, ?)
        """, (machine_id, today_str, technician, duration, work_desc, notes))
        
        # 2. Shift next date
        current_date_dt = datetime.strptime(today_str, "%Y-%m-%d")
        freq_upper = frequency.upper()
        if freq_upper == "DAILY":
            next_dt = current_date_dt + timedelta(days=1)
        elif freq_upper == "WEEKLY":
            next_dt = current_date_dt + timedelta(days=7)
        elif freq_upper == "MONTHLY":
            next_dt = current_date_dt + timedelta(days=30)
        elif freq_upper == "QUARTERLY":
            next_dt = current_date_dt + timedelta(days=90)
        elif freq_upper == "YEARLY":
            next_dt = current_date_dt + timedelta(days=365)
        else:
            next_dt = current_date_dt + timedelta(days=30)
            
        next_date_str = next_dt.strftime("%Y-%m-%d")
        
        # Reset checklist states to unchecked
        cursor.execute("SELECT checklist FROM preventive_schedules WHERE id = ?", (schedule_id,))
        checklist_str = cursor.fetchone()[0]
        states_str = ",".join(["0"] * len(checklist_str.split(","))) if checklist_str else ""
        
        # 3. Update schedule back to Scheduled, with new next_date
        cursor.execute("""
            UPDATE preventive_schedules
            SET status = 'Scheduled', next_date = ?, checklist_states = ?
            WHERE id = ?
        """, (next_date_str, states_str, schedule_id))
        
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False


PREVENTIVE_PROMPT_TEMPLATE = """You are a Lead Mechanical Reliability Engineer and SCADA Diagnostics Director specializing in rotating machinery.
Evaluate the following scheduled preventive maintenance item and generate a structured preventive maintenance report.

### OPERATIONAL INSTRUCTIONS & GUARDRAILS
1. Base all observations and recommendations strictly on the provided scheduled maintenance variables.
2. Never suggest that the machine is certified as safe for operation. All recommendations are advisory.
3. Do not include any introductory or concluding text (e.g., "Here is the report..."). Start directly with the first header.

### SCHEDULED MAINTENANCE ITEM
* Machine ID: {machine_id}
* Machine Type: {machine_type}
* Maintenance Category: {category}
* Frequency: {frequency}
* Assigned Technician: {technician}
* Next Maintenance Date: {next_date}
* Estimated Duration: {duration} minutes
* Priority: {priority}

### OUTPUT REPORT SPECIFICATION
Format your output exactly as shown below, using standard Markdown. Do not add or modify headers.

# PREVENTIVE BRIEF: {machine_id}

### 1. MAINTENANCE SUMMARY
Provide a brief, 2-sentence summary of the scheduled preventive maintenance scope and goals.

### 2. SUGGESTED PARTS TO INSPECT
List specific physical components that should be inspected or replaced for this type of task (e.g. spindle bits, coolant lines, electrical connectors).

### 3. ESTIMATED RISK
Provide an advisory risk assessment explaining potential consequences of delaying this maintenance.

### 4. SAFETY PRECAUTIONS
Detail the specific safety procedures required (e.g. Lockout/Tagout - LOTO, personal protective equipment - PPE, thermal cool down period).

### 5. PRIORITY EXPLANATION
Explain why this item is assigned the '{priority}' priority level.

### 6. TECHNICIAN NOTES
Add any custom instructions for the assigned technician ({technician}) to optimize task execution.
"""

def fetch_preventive_recommendations(schedule_data: dict, model_name: str = STANDARD_OLLAMA_MODEL) -> str:
    """
    Sends the scheduled PM item to the local Ollama service to obtain
    reliable safety precautions, risk analysis, and checklist advice.
    """
    import requests
    import json
    
    active_model = get_available_ollama_model(model_name)
    prompt = PREVENTIVE_PROMPT_TEMPLATE.format(
        machine_id=schedule_data.get("machine_id", "N/A"),
        machine_type=schedule_data.get("machine_type", "N/A"),
        category=schedule_data.get("category", "N/A"),
        frequency=schedule_data.get("frequency", "N/A"),
        technician=schedule_data.get("technician", "N/A"),
        next_date=schedule_data.get("next_date", "N/A"),
        duration=schedule_data.get("duration", 0),
        priority=schedule_data.get("priority", "N/A")
    )
    
    payload = {
        "model": active_model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.15
        }
    }
    
    url = "http://localhost:11434/api/generate"
    try:
        r = requests.post(url, json=payload, timeout=300)
        if r.status_code == 200:
            result = r.json()
            response_text = result.get("response", "").strip()
            if response_text:
                return response_text
            return "ERROR: Empty response returned from local LLM inference engine."
        elif r.status_code == 404:
            return f"ERROR: Selected LLM model '{active_model}' is not available on local Ollama service. Please run 'ollama pull {active_model}' in your terminal."
        else:
            return f"ERROR: Ollama server returned status code {r.status_code}. Response: {r.text}"
    except Exception as e:
        return f"ERROR: Diagnostic engine execution failed: {str(e)}"


