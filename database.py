import sqlite3
from datetime import datetime

DATABASE_NAME = "maintenance.db"


def create_connection():

    conn = sqlite3.connect(DATABASE_NAME)

    return conn


def create_table():

    conn = create_connection()

    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS work_orders(

    work_order_id INTEGER PRIMARY KEY AUTOINCREMENT,

    product_id TEXT,

    machine_type TEXT,

    air_temperature REAL,

    process_temperature REAL,

    rpm INTEGER,

    torque REAL,

    tool_wear INTEGER,

    machine_failure TEXT,

    priority TEXT,

    maintenance_type TEXT,

    engineer TEXT,

    status TEXT,

    created_date TEXT

  )
    """)

    conn.commit()

    conn.close()
    from datetime import datetime
def create_preventive_table():

    conn = create_connection()

    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS preventive_maintenance(

        schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,

        product_id TEXT,

        machine_type TEXT,

        maintenance_type TEXT,

        frequency TEXT,

        technician TEXT,

        scheduled_date TEXT,

        next_due_date TEXT,

        checklist TEXT,

        status TEXT,

        created_date TEXT

    )
    """)

    conn.commit()

    conn.close()
from datetime import datetime

def insert_preventive_schedule(

    product_id,

    machine_type,

    maintenance_type,

    frequency,

    technician,

    scheduled_date,

    next_due_date,

    checklist,

    status

):

    conn = create_connection()

    cursor = conn.cursor()

    created_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""

    INSERT INTO preventive_maintenance(

        product_id,

        machine_type,

        maintenance_type,

        frequency,

        technician,

        scheduled_date,

        next_due_date,

        checklist,

        status,

        created_date

    )

    VALUES(?,?,?,?,?,?,?,?,?,?)

    """,(

        product_id,

        machine_type,

        maintenance_type,

        frequency,

        technician,

        scheduled_date,

        next_due_date,

        checklist,

        status,

        created_date

    ))

    conn.commit()

    schedule_id = cursor.lastrowid

    conn.close()

    return schedule_id
def get_all_preventive_schedules():

    conn = create_connection()

    cursor = conn.cursor()

    cursor.execute("""

    SELECT *

    FROM preventive_maintenance

    ORDER BY schedule_id DESC

    """)

    records = cursor.fetchall()

    conn.close()

    return records
def update_preventive_status(schedule_id, status):

    conn = create_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE preventive_maintenance
        SET status = ?
        WHERE schedule_id = ?
        """,
        (status, schedule_id)
    )

    conn.commit()

    conn.close()
def delete_preventive_schedule(schedule_id):

    conn = create_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        DELETE FROM preventive_maintenance
        WHERE schedule_id = ?
        """,
        (schedule_id,)
    )

    conn.commit()

    conn.close()
def insert_work_order(
    product_id,
    machine_type,
    air_temperature,
    process_temperature,
    rpm,
    torque,
    tool_wear,
    machine_failure,
    priority,
    maintenance_type,
    engineer,
   ):

    conn = create_connection()

    cursor = conn.cursor()

    created_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
    INSERT INTO work_orders(

        product_id,

        machine_type,

        air_temperature,

        process_temperature,

        rpm,

        torque,

        tool_wear,

        machine_failure,

        priority,

        maintenance_type,

        engineer,

        status,

        created_date

    )

    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)

    """,

    (

        product_id,

        machine_type,

        air_temperature,

        process_temperature,

        rpm,

        torque,

        tool_wear,

        machine_failure,

        priority,

        maintenance_type,

        engineer,

        "Pending",

        created_date

    ))

    conn.commit()

    work_order_id = cursor.lastrowid

    conn.close()

    return work_order_id
def get_all_work_orders():

    conn = create_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            work_order_id,
            product_id,
            machine_type,
            air_temperature,
            process_temperature,
            rpm,
            torque,
            tool_wear,
            machine_failure,
            priority,
            maintenance_type,
            engineer,
            status,
            created_date
        FROM work_orders
        ORDER BY work_order_id DESC
    """)

    records = cursor.fetchall()

    conn.close()

    return records

def update_work_order_status(work_order_id, status):

    conn = create_connection()

    cursor = conn.cursor()

    cursor.execute("""
        UPDATE work_orders
        SET status = ?
        WHERE work_order_id = ?
    """, (status, work_order_id))

    conn.commit()

    conn.close()

def delete_work_order(work_order_id):

    conn = create_connection()

    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM work_orders
        WHERE work_order_id = ?
    """, (work_order_id,))

    conn.commit()

    conn.close()

if __name__ == "__main__":

    create_table()

    create_preventive_table()


    print("Database Created Successfully")