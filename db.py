"""Database layer for CampusFix. All SQLite code lives here, UI code lives in app.py."""
import sqlite3
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "campusfix.db"
UPLOAD_DIR = BASE_DIR / "uploads"

STATUSES = ["Pending", "In Progress", "Resolved"]
CATEGORIES = ["Electrical (fan/light)", "Furniture (bench/desk)", "Washroom/Cleanliness",
              "Water", "Internet/WiFi", "Other"]
LOCATIONS = ["Classroom", "Lab", "Washroom", "Library", "Hostel", "Canteen", "Corridor/Ground", "Other"]


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # rows can be used like dicts
    return conn


def init_db():
    UPLOAD_DIR.mkdir(exist_ok=True)
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                roll_no TEXT NOT NULL,
                category TEXT NOT NULL,
                location TEXT NOT NULL,
                description TEXT NOT NULL,
                photo_path TEXT,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)


def add_complaint(student_name, roll_no, category, location, description, photo_path=None):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO complaints
               (student_name, roll_no, category, location, description, photo_path, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (student_name, roll_no, category, location, description, photo_path, now, now),
        )
        return cur.lastrowid


def get_all_complaints(status=None):
    query = "SELECT * FROM complaints"
    params = ()
    if status and status != "All":
        query += " WHERE status = ?"
        params = (status,)
    query += " ORDER BY id DESC"
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(query, params).fetchall()]


def get_complaints_by_roll(roll_no):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM complaints WHERE roll_no = ? ORDER BY id DESC", (roll_no,)
        ).fetchall()
        return [dict(r) for r in rows]


def update_status(complaint_id, new_status):
    if new_status not in STATUSES:
        raise ValueError(f"Invalid status: {new_status}")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    with get_connection() as conn:
        conn.execute(
            "UPDATE complaints SET status = ?, updated_at = ? WHERE id = ?",
            (new_status, now, complaint_id),
        )
