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
CREATE TABLE IF NOT EXISTS memory (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150),
    price DECIMAL(10,2),
    speed_type INT NULL,
    speed_value INT NULL,
    modules_count INT NULL,
    modules_size INT NULL,
    price_per_gb DECIMAL(6,3),
    color VARCHAR(50),
    first_word_latency INT,
    cas_latency INT
);
""")

# --- Load data from JSONL file ---
with open("./jsonl/memory.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)

        # --- Handle possible variations ---
        speed_type = None
        speed_value = None
        if isinstance(data.get("speed"), list):
            if len(data["speed"]) == 2:
                speed_type, speed_value = data["speed"]
            elif len(data["speed"]) == 1:
                speed_value = data["speed"][0]
        elif isinstance(data.get("speed"), (int, float)):
            speed_value = data["speed"]

        modules_count = None
        modules_size = None
        if isinstance(data.get("modules"), list):
            if len(data["modules"]) == 2:
                modules_count, modules_size = data["modules"]
            elif len(data["modules"]) == 1:
                modules_size = data["modules"][0]
        elif isinstance(data.get("modules"), (int, float)):
            modules_size = data["modules"]

        # --- Insert row ---
        cursor.execute("""
            INSERT INTO memory (name, price, speed_type, speed_value, modules_count, modules_size,
                                price_per_gb, color, first_word_latency, cas_latency)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data.get("name"),
            data.get("price"),
            speed_type,
            speed_value,
            modules_count,
            modules_size,
            data.get("price_per_gb"),
            data.get("color"),
            data.get("first_word_latency"),
            data.get("cas_latency")
        ))

# --- Commit and close ---
conn.commit()
cursor.close()
conn.close()

print("✅ Memory data imported successfully!")
