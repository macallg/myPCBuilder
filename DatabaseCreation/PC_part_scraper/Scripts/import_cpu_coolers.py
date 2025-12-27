import json
import mysql.connector

# --- Database connection details ---
conn = mysql.connector.connect(
    host="",  # e.g. mydb.xxxxxx.us-east-1.rds.amazonaws.com
    user="",
    password="",
    database=""
)
cursor = conn.cursor()

# --- Create the table if it doesn't exist ---
cursor.execute("""
CREATE TABLE IF NOT EXISTS cpucoolers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150),
    price DECIMAL(10,2),
    rpm_min INT NULL,
    rpm_max INT NULL,
    noise_level DECIMAL(5,2) NULL,
    color VARCHAR(50),
    size INT NULL
);
""")

# --- Load data from JSONL file ---
with open("./jsonl/cpu-cooler.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)

        # --- Handle rpm field (can be single value or list) ---
        rpm_min = None
        rpm_max = None
        rpm = data.get("rpm")
        if isinstance(rpm, list):
            if len(rpm) >= 2:
                rpm_min, rpm_max = rpm[:2]
            elif len(rpm) == 1:
                rpm_max = rpm[0]
        elif isinstance(rpm, (int, float)):
            rpm_max = rpm

        # --- Clean up any list/dict types (convert to JSON strings) ---
        clean_data = {}
        for key, value in data.items():
            if isinstance(value, (list, dict)):
                clean_data[key] = json.dumps(value)
            else:
                clean_data[key] = value

        cursor.execute("""
            INSERT INTO cpucoolers (name, price, rpm_min, rpm_max, noise_level, color, size)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            clean_data.get("name"),
            clean_data.get("price"),
            rpm_min,
            rpm_max,
            clean_data.get("noise_level"),
            clean_data.get("color"),
            clean_data.get("size")
        ))

# --- Commit and close ---
conn.commit()
cursor.close()
conn.close()

print("✅ CPU cooler data imported successfully!")
