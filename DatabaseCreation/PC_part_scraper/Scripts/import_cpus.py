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
CREATE TABLE IF NOT EXISTS cpus (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    price DECIMAL(10,2),
    core_count INT,
    core_clock DECIMAL(3,1),
    boost_clock DECIMAL(3,1),
    microarchitecture VARCHAR(50),
    tdp INT,
    graphics VARCHAR(50)
);
""")

# --- Load data from JSONL file ---
with open("./jsonl/cpu.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)
        cursor.execute("""
            INSERT INTO cpus (name, price, core_count, core_clock, boost_clock, microarchitecture, tdp, graphics)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data["name"],
            data["price"],
            data["core_count"],
            data["core_clock"],
            data["boost_clock"],
            data["microarchitecture"],
            data["tdp"],
            data["graphics"]
        ))

# --- Commit and close ---
conn.commit()
cursor.close()
conn.close()

print("✅ CPU data imported successfully!")
