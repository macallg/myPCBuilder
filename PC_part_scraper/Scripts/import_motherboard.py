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
CREATE TABLE IF NOT EXISTS motherboards (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150),
    price DECIMAL(10,2),
    socket VARCHAR(50),
    form_factor VARCHAR(50),
    max_memory INT,
    memory_slots INT,
    color VARCHAR(50)
);
""")

# --- Load data from JSONL file ---
with open("./jsonl/motherboard.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)
        cursor.execute("""
            INSERT INTO motherboards (name, price, socket, form_factor, max_memory, memory_slots, color)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            data["name"],
            data["price"],
            data["socket"],
            data["form_factor"],
            data["max_memory"],
            data["memory_slots"],
            data["color"]
        ))

# --- Commit and close ---
conn.commit()
cursor.close()
conn.close()

print("✅ Motherboard data imported successfully!")
