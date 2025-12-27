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
CREATE TABLE IF NOT EXISTS powersupplies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150),
    price DECIMAL(10,2),
    type VARCHAR(50),
    efficiency VARCHAR(50),
    wattage INT,
    modular VARCHAR(50),
    color VARCHAR(50)
);
""")

# --- Load data from JSONL file ---
with open("./jsonl/power-supply.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)
        cursor.execute("""
            INSERT INTO powersupplies (name, price, type, efficiency, wattage, modular, color)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            data["name"],
            data["price"],
            data["type"],
            data["efficiency"],
            data["wattage"],
            data["modular"],
            data["color"]
        ))

# --- Commit and close ---
conn.commit()
cursor.close()
conn.close()

print("✅ Power supply data imported successfully!")
