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
CREATE TABLE IF NOT EXISTS internalharddrives (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150),
    price DECIMAL(10,2),
    capacity INT,
    price_per_gb DECIMAL(6,3),
    type VARCHAR(50),
    cache INT NULL,
    form_factor VARCHAR(50),
    interface VARCHAR(100)
);
""")

# --- Load data from JSONL file ---
with open("./jsonl/internal-hard-drive.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)

        cursor.execute("""
            INSERT INTO internalharddrives
                (name, price, capacity, price_per_gb, type, cache, form_factor, interface)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data.get("name"),
            data.get("price"),
            data.get("capacity"),
            data.get("price_per_gb"),
            data.get("type"),
            data.get("cache"),
            data.get("form_factor"),
            data.get("interface")
        ))

# --- Commit and close ---
conn.commit()
cursor.close()
conn.close()

print("✅ Internal hard drive data imported successfully!")
