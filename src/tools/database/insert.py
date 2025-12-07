import sqlite3
from typing import Dict
from datetime import datetime, timezone

# Dummy insert function
def insert_to_db(structured_json,table_name):
    """
    Inserts extracted KYC data into a local SQLite database.
    Creates the DB and table automatically if not present.
    """
    try:
        # 1️⃣ Connect to DB (creates file if it doesn’t exist)
        conn = sqlite3.connect("kyc_data.db")
        cursor = conn.cursor()

        # 2️⃣ Create table if not exists
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {table_name} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                unique_id_number TEXT UNIQUE,
                dob TEXT,
                utc_inserted_at TEXT
            )
        """)
        name = structured_json.get("name")
        uid = structured_json.get("unique_id_number")
        dob = structured_json.get("dob")

        # Current UTC timestamp in ISO 8601 format
        utc_now = datetime.now(timezone.utc).isoformat()

        # 3️⃣ Insert record
        cursor.execute(f"""
            INSERT OR IGNORE INTO {table_name} (name, unique_id_number, dob, utc_inserted_at)
            VALUES (?, ?, ?, ?)
        """, (
            name,
            uid,
            dob,
            utc_now
        ))


        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print("❌ DB Insert Error:", e)
        return False