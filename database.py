
import sqlite3
import hashlib
import secrets
import hmac
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "findit.db"


# DATABASE CONNECTION
def connect_db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# CREATE AND UPDATE TABLES
def create_table():

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            category TEXT,
            description TEXT,
            location TEXT,
            date TEXT,
            status TEXT,
            image_path TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student'
                CHECK(role IN ('student', 'admin')),
            created_at TEXT NOT NULL
        )
    """)

    # Safely add user_id to existing items table
    cursor.execute("PRAGMA table_info(items)")
    columns = [column[1] for column in cursor.fetchall()]

    if "user_id" not in columns:
        cursor.execute("""
            ALTER TABLE items
            ADD COLUMN user_id INTEGER REFERENCES users(id)
        """)

    conn.commit()
    conn.close()


# PASSWORD SECURITY
def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        310000
    )

    return salt.hex(), password_hash.hex()


# USER REGISTRATION
def register_user(full_name, email, password):

    full_name = full_name.strip()
    email = email.strip().lower()

    if not full_name or not email or not password:
        return False, "All required fields must be completed."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    salt, password_hash = hash_password(password)

    conn = connect_db()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO users
            (full_name, email, password_hash, password_salt,
             role, created_at)
            VALUES (?, ?, ?, ?, 'student', ?)
        """, (
            full_name,
            email,
            password_hash,
            salt,
            datetime.now(timezone.utc).isoformat()
        ))

        conn.commit()
        return True, "Account created successfully!"

    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."

    finally:
        conn.close()


# USER LOGIN
def authenticate_user(email, password):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, full_name, email, password_hash,
               password_salt, role
        FROM users
        WHERE email = ?
    """, (email.strip().lower(),))

    user = cursor.fetchone()
    conn.close()

    if user is None:
        return None

    user_id, full_name, email, stored_hash, stored_salt, role = user

    _, entered_hash = hash_password(
        password,
        bytes.fromhex(stored_salt)
    )

    if not hmac.compare_digest(entered_hash, stored_hash):
        return None

    return {
        "id": user_id,
        "full_name": full_name,
        "email": email,
        "role": role
    }


# SAVE ITEM REPORT
def save_item(name, category, description,
              location, date, status, image_path,
              user_id=None):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO items
        (item_name, category, description,
         location, date, status, image_path, user_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        name, category, description,
        location, date, status, image_path, user_id
    ))

    conn.commit()
    conn.close()


# GET ALL REPORTS
def get_items():

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM items ORDER BY id DESC")
    records = cursor.fetchall()

    conn.close()
    return records


# GET REPORTS BELONGING TO ONE USER
def get_user_items(user_id):

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM items
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,))

    records = cursor.fetchall()

    conn.close()
    return records


if __name__ == "__main__":

    create_table()
    print("FindIt AI database is ready!")
