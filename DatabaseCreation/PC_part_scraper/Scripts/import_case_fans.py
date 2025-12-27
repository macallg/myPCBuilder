import json
import mysql.connector

# --- Connect to your MySQL database ---
conn = mysql.connector.connect(
    host="",  # e.g. mydb.xxxxxx.us-east-1.rds.amazonaws.com
    user="",
    password="",
    database=""
)
cursor = conn.cursor()

# --- Create the table ---
cursor.execute("""
CREATE TABLE IF NOT EXISTS case_fans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150),
    price DECIMAL(10,2),
    size INT,
    color VARCHAR(50),
    rpm_min INT NULL,
    rpm_max INT NULL,
    airflow_min DECIMAL(10,2) NULL,
    airflow_max DECIMAL(10,2) NULL,
    noise_min DECIMAL(10,2) NULL,
    noise_max DECIMAL(10,2) NULL,
    pwm BOOLEAN
);
""")

# --- Load and insert data ---
with open("./jsonl/case-fan.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)

        # --- Handle rpm (can be list, single number, or null)
        rpm_min = rpm_max = None
        rpm = data.get("rpm")
        if isinstance(rpm, list):
            if len(rpm) == 2:
                rpm_min, rpm_max = rpm
            elif len(rpm) == 1:
                rpm_min = rpm[0]
        elif isinstance(rpm, (int, float)):
            rpm_min = rpm

        # --- Handle airflow
        airflow_min = airflow_max = None
        airflow = data.get("airflow")
        if isinstance(airflow, list):
            if len(airflow) == 2:
                airflow_min, airflow_max = airflow
            elif len(airflow) == 1:
                airflow_min = airflow[0]
        elif isinstance(airflow, (int, float)):
            airflow_min = airflow

        # --- Handle noise_level
        noise_min = noise_max = None
        noise = data.get("noise_level")
        if isinstance(noise, list):
            if len(noise) == 2:
                noise_min, noise_max = noise
            elif len(noise) == 1:
                noise_min = noise[0]
        elif isinstance(noise, (int, float)):
            noise_min = noise

        # --- Insert the row ---
        cursor.execute("""
            INSERT INTO case_fans
            (name, price, size, color, rpm_min, rpm_max, airflow_min, airflow_max, noise_min, noise_max, pwm)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data.get("name"),
            data.get("price"),
            data.get("size"),
            data.get("color"),
            rpm_min,
            rpm_max,
            airflow_min,
            airflow_max,
            noise_min,
            noise_max,
            data.get("pwm")
        ))

conn.commit()
cursor.close()
conn.close()

print("✅ Case fan data imported successfully!")
