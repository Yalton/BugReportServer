import os
import sqlite3

DB_PATH = os.environ.get("DB_PATH", "reports.db")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            received_at TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            os TEXT,
            engine_version TEXT,
            client_timestamp TEXT,
            resolved INTEGER DEFAULT 0
        )
    """)
    return conn


def check() -> None:
    """Read from the database; raises when it cannot be read."""
    conn = get_db()
    try:
        conn.execute("SELECT 1 FROM reports LIMIT 1").fetchone()
    finally:
        conn.close()
