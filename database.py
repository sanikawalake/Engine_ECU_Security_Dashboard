import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("engine_ecu.db")
DEMO_SECRET = "DEMO_ONLY_CHANGE_THIS_KEY_7f91a2c4"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    conn.execute("""
      CREATE TABLE IF NOT EXISTS ecu_registry (
        ecu_id TEXT PRIMARY KEY,
        secret_key TEXT NOT NULL,
        active INTEGER NOT NULL DEFAULT 1,
        last_sequence INTEGER NOT NULL DEFAULT 0
      )
    """)
    conn.execute("""
      CREATE TABLE IF NOT EXISTS security_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
        ecu_id TEXT NOT NULL,
        event_type TEXT NOT NULL,
        status TEXT NOT NULL,
        reason TEXT NOT NULL,
        payload TEXT NOT NULL
      )
    """)
    conn.execute("""
      INSERT OR IGNORE INTO ecu_registry(ecu_id, secret_key, active, last_sequence)
      VALUES (?, ?, 1, 0)
    """, ("ENGINE_ECU_001", DEMO_SECRET))
    conn.commit()
    conn.close()

def log_event(ecu_id, event_type, status, reason, payload):
    import json
    conn = get_connection()
    conn.execute("""
      INSERT INTO security_events(ecu_id, event_type, status, reason, payload)
      VALUES (?, ?, ?, ?, ?)
    """, (ecu_id, event_type, status, reason, json.dumps(payload)))
    conn.commit()
    conn.close()
