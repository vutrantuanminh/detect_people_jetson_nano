# database.py — SQLite Event Logging
import sqlite3
import time
from datetime import datetime


class Database:
    """SQLite database for logging people counting events."""

    def __init__(self, db_path):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Create tables if they don't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL NOT NULL,
                datetime TEXT NOT NULL,
                direction TEXT NOT NULL,
                total_in INTEGER NOT NULL,
                total_out INTEGER NOT NULL,
                current_inside INTEGER NOT NULL
            )
        """)
        try:
            cursor.execute("ALTER TABLE events ADD COLUMN image_path TEXT")
        except sqlite3.OperationalError:
            pass  # Column already exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS hourly_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                hour INTEGER NOT NULL,
                total_in INTEGER DEFAULT 0,
                total_out INTEGER DEFAULT 0,
                UNIQUE(date, hour)
            )
        """)
        conn.commit()
        conn.close()

    def log_event(self, direction, total_in, total_out, current_inside, image_path=""):
        """Log a crossing event."""
        now = time.time()
        dt = datetime.fromtimestamp(now)
        dt_str = dt.strftime("%Y-%m-%d %H:%M:%S")
        date_str = dt.strftime("%Y-%m-%d")
        hour = dt.hour

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Log event
        cursor.execute(
            "INSERT INTO events (timestamp, datetime, direction, total_in, total_out, current_inside, image_path) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (now, dt_str, direction, total_in, total_out, current_inside, image_path)
        )

        # Update hourly stats — compatible with older SQLite versions
        cursor.execute(
            "SELECT total_in, total_out FROM hourly_stats WHERE date=? AND hour=?",
            (date_str, hour)
        )
        existing = cursor.fetchone()
        if existing:
            cursor.execute(
                "UPDATE hourly_stats SET total_in=?, total_out=? WHERE date=? AND hour=?",
                (total_in, total_out, date_str, hour)
            )
        else:
            cursor.execute(
                "INSERT INTO hourly_stats (date, hour, total_in, total_out) VALUES (?, ?, ?, ?)",
                (date_str, hour, total_in, total_out)
            )

        conn.commit()
        conn.close()

    def get_today_stats(self):
        """Get today's hourly statistics."""
        date_str = datetime.now().strftime("%Y-%m-%d")
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT hour, total_in, total_out FROM hourly_stats WHERE date=? ORDER BY hour",
            (date_str,)
        )
        rows = cursor.fetchall()
        conn.close()

        stats = []
        for row in rows:
            stats.append({
                "hour": row[0],
                "total_in": row[1],
                "total_out": row[2]
            })
        return stats

    def get_recent_events(self, limit=20):
        """Get most recent events."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT datetime, direction, total_in, total_out, current_inside, image_path FROM events ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        rows = cursor.fetchall()
        conn.close()

        events = []
        for row in rows:
            # Handle old rows where image_path might be NULL
            img_path = row[5] if row[5] is not None else ""
            events.append({
                "datetime": row[0],
                "direction": row[1],
                "total_in": row[2],
                "total_out": row[3],
                "current_inside": row[4],
                "image_path": img_path
            })
        return events
    def get_latest_counts(self):
        """Get the latest total_in and total_out from events table."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT total_in, total_out FROM events ORDER BY id DESC LIMIT 1"
        )
        row = cursor.fetchone()
        conn.close()

        if row:
            return row[0], row[1]
        return 0, 0
