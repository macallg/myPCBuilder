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

# --- Create table if it doesn't exist ---
cursor.execute("""
CREATE TABLE IF NOT EXISTS cases (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150),
    price DECIMAL(10,2),
    type VARCHAR(50),
    color VARCHAR(50),
    psu VARCHAR(50) NULL,
    side_panel VARCHAR(50),
    external_volume DECIMAL(10,2),
    internal_35_bays INT
);
""")

# --- Load data and insert into table ---
with open("./jsonl/case.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)

        cursor.execute("""
            INSERT INTO cases
            (name, price, type, color, psu, side_panel, external_volume, internal_35_bays)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data.get("name"),
            data.get("price"),
            data.get("type"),
            data.get("color"),
            data.get("psu"),
            data.get("side_panel"),
            data.get("external_volume"),
            data.get("internal_35_bays")
        ))

conn.commit()
cursor.close()
conn.close()

print("✅ Case data imported successfully!")
