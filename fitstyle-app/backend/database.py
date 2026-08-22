"""
FitStyle Butler - Database layer (SQLite)
users sekarang punya akun beneran (email + password_hash), bukan profil dummy.
Data fisik (face_shape dkk) nullable - baru keisi pas user selesai onboarding.
"""
import sqlite3
import os
import uuid
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(__file__), "fitstyle_butler.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    name VARCHAR(100) NOT NULL,
    face_shape VARCHAR(50),
    skin_tone VARCHAR(50),
    height_cm INT,
    weight_kg INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS agendas (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) REFERENCES users(id),
    event_name VARCHAR(150) NOT NULL,
    event_type VARCHAR(50),
    event_datetime TIMESTAMP NOT NULL,
    recommended_outfit TEXT,
    is_notified BOOLEAN DEFAULT 0
);

CREATE TABLE IF NOT EXISTS push_subscriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id VARCHAR(36) REFERENCES users(id),
    endpoint TEXT UNIQUE NOT NULL,
    p256dh TEXT NOT NULL,
    auth TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript(SCHEMA)


# ---------- Users / Auth ----------
def create_user(email: str, password_hash: str, name: str) -> str:
    user_id = str(uuid.uuid4())
    with get_db() as conn:
        conn.execute(
            "INSERT INTO users (id, email, password_hash, name) VALUES (?,?,?,?)",
            (user_id, email.lower().strip(), password_hash, name.strip()),
        )
    return user_id


def get_user_by_email(email: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower().strip(),)).fetchone()
        return dict(row) if row else None


def get_user(user_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (str(user_id),)).fetchone()
        return dict(row) if row else None


def update_profile(user_id: str, face_shape: str, skin_tone: str, height_cm: int, weight_kg: int, name: str | None = None):
    with get_db() as conn:
        if name:
            conn.execute(
                "UPDATE users SET face_shape=?, skin_tone=?, height_cm=?, weight_kg=?, name=? WHERE id=?",
                (face_shape, skin_tone, height_cm, weight_kg, name.strip(), str(user_id)),
            )
        else:
            conn.execute(
                "UPDATE users SET face_shape=?, skin_tone=?, height_cm=?, weight_kg=? WHERE id=?",
                (face_shape, skin_tone, height_cm, weight_kg, str(user_id)),
            )


def delete_user_cascade(user_id: str):
    """Hapus akun + semua data terkait (agenda, subscription push). Permanen."""
    with get_db() as conn:
        conn.execute("DELETE FROM push_subscriptions WHERE user_id = ?", (str(user_id),))
        conn.execute("DELETE FROM agendas WHERE user_id = ?", (str(user_id),))
        conn.execute("DELETE FROM users WHERE id = ?", (str(user_id),))


# ---------- Agendas ----------
def create_agenda(agenda_id, user_id, event_name, event_type, event_datetime_iso, outfit_summary):
    with get_db() as conn:
        conn.execute(
            """INSERT INTO agendas (id, user_id, event_name, event_type, event_datetime, recommended_outfit, is_notified)
               VALUES (?,?,?,?,?,?,0)""",
            (agenda_id, str(user_id), event_name, event_type, event_datetime_iso, outfit_summary),
        )


def list_agendas(user_id: str):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM agendas WHERE user_id = ? ORDER BY event_datetime ASC",
            (str(user_id),),
        ).fetchall()
        return [dict(r) for r in rows]


def delete_agenda(agenda_id: str, user_id: str):
    """Hanya hapus kalau agenda ini memang milik user yang lagi login."""
    with get_db() as conn:
        conn.execute("DELETE FROM agendas WHERE id = ? AND user_id = ?", (agenda_id, str(user_id)))


def due_agendas(window_minutes: int = 30):
    with get_db() as conn:
        rows = conn.execute(
            f"""SELECT * FROM agendas
                WHERE is_notified = 0
                AND datetime(event_datetime) <= datetime('now', '+{window_minutes} minutes')
                AND datetime(event_datetime) >= datetime('now', '-5 minutes')"""
        ).fetchall()
        return [dict(r) for r in rows]


def mark_notified(agenda_id: str):
    with get_db() as conn:
        conn.execute("UPDATE agendas SET is_notified = 1 WHERE id = ?", (agenda_id,))


# ---------- Push subscriptions ----------
def save_subscription(user_id: str, endpoint: str, p256dh: str, auth: str):
    with get_db() as conn:
        conn.execute(
            """INSERT INTO push_subscriptions (user_id, endpoint, p256dh, auth)
               VALUES (?,?,?,?)
               ON CONFLICT(endpoint) DO UPDATE SET user_id=excluded.user_id, p256dh=excluded.p256dh, auth=excluded.auth""",
            (str(user_id), endpoint, p256dh, auth),
        )


def get_subscriptions_for_user(user_id: str):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM push_subscriptions WHERE user_id = ?", (str(user_id),)
        ).fetchall()
        return [dict(r) for r in rows]
