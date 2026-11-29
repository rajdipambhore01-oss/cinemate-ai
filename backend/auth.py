import sqlite3
import hashlib
import secrets
import hmac
import re
import json
from pathlib import Path


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_DIR = BASE_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "cinemate.db"


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():

    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def init_db():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        )
    """)

    # Add new columns to existing database safely
    existing_columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(users)"
        ).fetchall()
    ]

    new_columns = {
        "google_sub": "TEXT",
        "last_login": "TIMESTAMP",
        "login_count": "INTEGER DEFAULT 0"
    }

    for column, definition in new_columns.items():

        if column not in existing_columns:

            cursor.execute(
                f"ALTER TABLE users ADD COLUMN {column} {definition}"
            )

    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS
        idx_users_google_sub
        ON users(google_sub)
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS favorites (

            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            movie_id TEXT NOT NULL,
            movie_data TEXT NOT NULL,
            explanation TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (user_id)
                REFERENCES users(id)
                ON DELETE CASCADE,

            UNIQUE(user_id, movie_id)

        )
    """)

    conn.commit()
    conn.close()


# ==========================================
# PASSWORD HASHING
# ==========================================

def hash_password(password, salt=None):

    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        600000
    )

    return password_hash.hex(), salt


# ==========================================
# LOGIN TRACKING
# ==========================================

def update_login_tracking(user_id):

    conn = get_connection()

    try:

        conn.execute("""
            UPDATE users
            SET last_login = CURRENT_TIMESTAMP,
                login_count = COALESCE(login_count, 0) + 1
            WHERE id = ?
        """, (user_id,))

        conn.commit()

    finally:
        conn.close()


# ==========================================
# USER REGISTRATION
# ==========================================

def register_user(full_name, email, password):

    full_name = full_name.strip()
    email = email.strip().lower()

    if not full_name:
        return False, "Please enter your full name."

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "Please enter a valid email address."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    password_hash, salt = hash_password(password)

    conn = None

    try:

        conn = get_connection()

        conn.execute("""
            INSERT INTO users
            (full_name, email, password_hash, salt)
            VALUES (?, ?, ?, ?)
        """, (
            full_name,
            email,
            password_hash,
            salt
        ))

        conn.commit()

        return True, "Registration successful!"

    except sqlite3.IntegrityError:

        return False, "This email is already registered."

    except sqlite3.Error:

        return False, "Database error. Please try again."

    finally:

        if conn:
            conn.close()


# ==========================================
# EMAIL PASSWORD LOGIN
# ==========================================

def login_user(email, password):

    email = email.strip().lower()

    conn = None

    try:

        conn = get_connection()

        user = conn.execute("""
            SELECT id, full_name, email,
                   password_hash, salt
            FROM users
            WHERE email = ?
        """, (email,)).fetchone()

        if user is None:
            return False, None

        entered_hash, _ = hash_password(
            password,
            user["salt"]
        )

        if hmac.compare_digest(
            entered_hash,
            user["password_hash"]
        ):

            user_data = {
                "id": user["id"],
                "full_name": user["full_name"],
                "email": user["email"]
            }

            conn.execute("""
                UPDATE users
                SET last_login = CURRENT_TIMESTAMP,
                    login_count = COALESCE(login_count, 0) + 1
                WHERE id = ?
            """, (user["id"],))

            conn.commit()

            return True, user_data

        return False, None

    except sqlite3.Error:

        return False, None

    finally:

        if conn:
            conn.close()


# ==========================================
# GOOGLE LOGIN / USER REGISTRATION
# ==========================================

def google_login_user(full_name, email, google_sub):

    full_name = (full_name or "").strip()
    email = (email or "").strip().lower()
    google_sub = (google_sub or "").strip()

    if not full_name or not google_sub:
        return False, None, "Google account information is incomplete."

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, None, "Invalid Google email address."

    conn = None

    try:

        conn = get_connection()

        user = conn.execute("""
            SELECT *
            FROM users
            WHERE email = ?
        """, (email,)).fetchone()

        if user:

            # Prevent linking another Google identity
            if user["google_sub"] and user["google_sub"] != google_sub:
                return False, None, "This email is linked to another Google account."

            conn.execute("""
                UPDATE users
                SET full_name = ?,
                    google_sub = ?,
                    last_login = CURRENT_TIMESTAMP,
                    login_count = COALESCE(login_count, 0) + 1
                WHERE id = ?
            """, (
                full_name,
                google_sub,
                user["id"]
            ))

            user_id = user["id"]

        else:

            random_password = secrets.token_urlsafe(32)
            password_hash, salt = hash_password(random_password)

            cursor = conn.execute("""
                INSERT INTO users
                (
                    full_name,
                    email,
                    password_hash,
                    salt,
                    google_sub,
                    last_login,
                    login_count
                )
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, 1)
            """, (
                full_name,
                email,
                password_hash,
                salt,
                google_sub
            ))

            user_id = cursor.lastrowid

        conn.commit()

        user_data = {
            "id": user_id,
            "full_name": full_name,
            "email": email
        }

        return True, user_data, "Google login successful!"

    except sqlite3.Error:

        return False, None, "Unable to process Google login."

    finally:

        if conn:
            conn.close()


# ==========================================
# GET USER PROFILE
# ==========================================

def get_user(user_id):

    conn = None

    try:

        conn = get_connection()

        user = conn.execute("""
            SELECT id, full_name, email,
                   created_at, last_login, login_count
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        if user:

            return dict(user)

        return None

    except sqlite3.Error:

        return None

    finally:

        if conn:
            conn.close()


# ==========================================
# ADMIN - GET ALL REGISTERED USERS
# ==========================================

def get_all_users():

    conn = None

    try:

        conn = get_connection()

        users = conn.execute("""
            SELECT
                id,
                full_name,
                email,
                created_at,
                last_login,
                login_count,
                CASE
                    WHEN google_sub IS NOT NULL
                    THEN 'Google'
                    ELSE 'Email/Password'
                END AS login_method
            FROM users
            ORDER BY created_at DESC
        """).fetchall()

        return [dict(user) for user in users]

    except sqlite3.Error:

        return []

    finally:

        if conn:
            conn.close()


# ==========================================
# ADD MOVIE TO FAVORITES
# ==========================================

def add_favorite(user_id, movie, explanation=""):

    if not isinstance(movie, dict):
        return False, "Invalid movie information."

    movie_id = movie.get("id") or movie.get("movie_id")

    if movie_id is None:
        return False, "Movie ID is missing."

    movie_id = str(movie_id)

    conn = None

    try:

        movie_data = json.dumps(
            movie,
            ensure_ascii=False
        )

        conn = get_connection()

        conn.execute("""
            INSERT INTO favorites
            (user_id, movie_id, movie_data, explanation)
            VALUES (?, ?, ?, ?)

            ON CONFLICT(user_id, movie_id)
            DO UPDATE SET
                movie_data = excluded.movie_data,
                explanation = excluded.explanation
        """, (
            user_id,
            movie_id,
            movie_data,
            explanation
        ))

        conn.commit()

        return True, "Movie added to favorites!"

    except sqlite3.Error:

        return False, "Unable to save favorite movie."

    finally:

        if conn:
            conn.close()


# ==========================================
# GET USER FAVORITES
# ==========================================

def get_user_favorites(user_id):

    conn = None

    try:

        conn = get_connection()

        rows = conn.execute("""
            SELECT movie_id, movie_data,
                   explanation, created_at
            FROM favorites
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,)).fetchall()

        favorites = []

        for row in rows:

            try:
                movie = json.loads(row["movie_data"])
            except (json.JSONDecodeError, TypeError):
                continue

            favorites.append({
                "movie": movie,
                "movie_id": row["movie_id"],
                "explanation": row["explanation"],
                "created_at": row["created_at"]
            })

        return favorites

    except sqlite3.Error:

        return []

    finally:

        if conn:
            conn.close()


# ==========================================
# REMOVE MOVIE FROM FAVORITES
# ==========================================

def remove_favorite(user_id, movie_id):

    conn = None

    try:

        conn = get_connection()

        cursor = conn.execute("""
            DELETE FROM favorites
            WHERE user_id = ?
            AND movie_id = ?
        """, (
            user_id,
            str(movie_id)
        ))

        conn.commit()

        if cursor.rowcount > 0:
            return True, "Movie removed from favorites."

        return False, "Favorite movie not found."

    except sqlite3.Error:

        return False, "Unable to remove favorite movie."

    finally:

        if conn:
            conn.close()


# ==========================================
# INITIALIZE DATABASE
# ==========================================

init_db()