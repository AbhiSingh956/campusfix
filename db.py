"""Database layer for CampusFix. All SQLite code lives here, UI code lives in app.py."""
import sqlite3
import secrets
import hashlib
import os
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
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'student'
            )
        """)
        try:
            conn.execute("ALTER TABLE complaints ADD COLUMN user_email TEXT")
        except sqlite3.OperationalError:
            pass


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
def hash_password(password):
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
    return salt.hex() + "$" + h.hex()


def register_user(name, email, password, role="student"):
    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                (name, email.lower().strip(), hash_password(password), role),
            )
        return True
    except sqlite3.IntegrityError:
        return False

def verify_password(password, stored):
    salt_hex, hash_hex = stored.split("$")
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 100000)
    return h.hex() == hash_hex


def login_user(email, password):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (email.lower().strip(),)
        ).fetchone()
    if row and verify_password(password, row["password_hash"]):
        return dict(row)
    return None

def make_admin(email):
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET role = 'admin' WHERE email = ?",
            (email.lower().strip(),),
        )

def set_complaint_user(complaint_id, email):
    with get_connection() as conn:
        conn.execute(
            "UPDATE complaints SET user_email = ? WHERE id = ?",
            (email, complaint_id),
        )


def get_complaints_by_email(email):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM complaints WHERE user_email = ? ORDER BY id DESC",
            (email,),
        ).fetchall()
    return [dict(r) for r in rows]

def find_similar_complaint(category, location):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM complaints "
            "WHERE category = ? AND location = ? "
            "AND status IN ('Pending', 'In Progress') "
            "ORDER BY id DESC LIMIT 1",
            (category, location),
        ).fetchone()
    return row["id"] if row else None


CATEGORY_KEYWORDS = {
    "Electrical (fan/light)": {"fan", "fans", "light", "lights", "bulb", "tubelight", "switch", "socket", "wire", "electricity", "projector"},
    "Furniture (bench/desk)": {"bench", "benches", "desk", "desks", "chair", "chairs", "table", "tables"},
    "Washroom/Cleanliness": {"washroom", "toilet", "bathroom", "dirty", "clean", "garbage", "dustbin", "smell", "flush"},
    "Water": {"water", "tap", "taps", "cooler", "leak", "leaking", "purifier"},
    "Internet/WiFi": {"wifi", "internet", "network", "router", "wi-fi"},
}


def suggest_category(text):
    words = set(text.lower().replace(",", " ").replace(".", " ").split())
    best, best_score = None, 0
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = len(words & keywords)
        if score > best_score:
            best, best_score = category, score
    return best

def ensure_admin(email, password):
    if not email or not password:
        return
    email = email.lower().strip()
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if row:
        make_admin(email)
    else:
        register_user("Admin", email, password, role="admin")

from datetime import timedelta

SESSION_DAYS = 1


def _ensure_sessions_table(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS sessions ("
        "token TEXT PRIMARY KEY, email TEXT NOT NULL, created_at TEXT NOT NULL)"
    )


def create_session(email):
    token = secrets.token_urlsafe(24)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        _ensure_sessions_table(conn)
        conn.execute(
            "INSERT INTO sessions (token, email, created_at) VALUES (?, ?, ?)",
            (token, email, now),
        )
    return token


def get_user_by_token(token):
    if not token:
        return None
    with get_connection() as conn:
        _ensure_sessions_table(conn)
        s = conn.execute(
            "SELECT email, created_at FROM sessions WHERE token = ?", (token,)
        ).fetchone()
        if not s:
            return None
        created = datetime.strptime(s["created_at"], "%Y-%m-%d %H:%M:%S")
        if datetime.now() - created > timedelta(days=SESSION_DAYS):
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            return None
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (s["email"],)
        ).fetchone()
    return dict(row) if row else None


def delete_session(token):
    if not token:
        return
    with get_connection() as conn:
        _ensure_sessions_table(conn)
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))