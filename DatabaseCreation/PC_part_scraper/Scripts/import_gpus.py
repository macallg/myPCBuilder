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
CREATE TABLE IF NOT EXISTS gpus (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    price DECIMAL(10,2),
    chipset VARCHAR(100),
    memory INT,
    core_clock DECIMAL(6,2),
    boost_clock DECIMAL(6,2),
    color VARCHAR(50),
    length INT
);
""")

# --- Load data from JSONL file ---
with open("./jsonl/video-card.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)
        cursor.execute("""
            INSERT INTO gpus (name, price, chipset, memory, core_clock, boost_clock, color, length)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data["name"],
            data["price"],
            data["chipset"],
            data["memory"],
            data["core_clock"],
            data["boost_clock"],
            data["color"],
            data["length"]
        ))

# --- Commit and close ---
conn.commit()
cursor.close()
conn.close()

print("✅ GPU data imported successfully!")
