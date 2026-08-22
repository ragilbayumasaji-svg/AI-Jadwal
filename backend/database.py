"""
FitStyle Butler v2 - Database layer (SQLite)
Desain: single-user personal assistant (tanpa login).
Tabel: users (1 baris = profil majikan), agendas, chat_histories.
"""
import sqlite3
import os
import json
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(__file__), "database.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    nama_panggilan VARCHAR(100) NOT NULL,
    gender VARCHAR(20) NOT NULL,
    style_pref VARCHAR(50) NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS agendas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    judul VARCHAR(150) NOT NULL,
    event_type VARCHAR(50) DEFAULT 'casual',
    waktu TIMESTAMP NOT NULL,
    outfit TEXT,
    barang_bawaan TEXT,
    is_triggered BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS chat_histories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript(SCHEMA)


# ---------- Profile (single row, id selalu 1) ----------
def get_profile():
    with get_db() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
        return dict(row) if row else None


def upsert_profile(nama_panggilan: str, gender: str, style_pref: str):
    with get_db() as conn:
        conn.execute(
            """INSERT INTO users (id, nama_panggilan, gender, style_pref, updated_at)
               VALUES (1, ?, ?, ?, CURRENT_TIMESTAMP)
               ON CONFLICT(id) DO UPDATE SET
                 nama_panggilan=excluded.nama_panggilan,
                 gender=excluded.gender,
                 style_pref=excluded.style_pref,
                 updated_at=CURRENT_TIMESTAMP""",
            (nama_panggilan.strip(), gender, style_pref),
        )
    return get_profile()


# ---------- Agendas ----------
def create_agenda(judul, event_type, waktu_iso, outfit_json, barang_bawaan_json):
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO agendas (judul, event_type, waktu, outfit, barang_bawaan, is_triggered)
               VALUES (?,?,?,?,?,0)""",
            (judul, event_type, waktu_iso, outfit_json, barang_bawaan_json),
        )
        return cur.lastrowid


def list_agendas():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM agendas ORDER BY waktu ASC").fetchall()
        return [dict(r) for r in rows]


def get_agenda(agenda_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM agendas WHERE id = ?", (agenda_id,)).fetchone()
        return dict(row) if row else None


def update_agenda(agenda_id: int, **fields):
    if not fields:
        return
    cols = ", ".join(f"{k} = ?" for k in fields.keys())
    values = list(fields.values()) + [agenda_id]
    with get_db() as conn:
        conn.execute(f"UPDATE agendas SET {cols} WHERE id = ?", values)


def delete_agenda(agenda_id: int):
    with get_db() as conn:
        conn.execute("DELETE FROM agendas WHERE id = ?", (agenda_id,))


def mark_triggered(agenda_id: int, triggered: bool = True):
    with get_db() as conn:
        conn.execute("UPDATE agendas SET is_triggered = ? WHERE id = ?", (1 if triggered else 0, agenda_id))


def snooze_agenda(agenda_id: int, minutes: int = 10):
    with get_db() as conn:
        conn.execute(
            f"UPDATE agendas SET waktu = datetime(waktu, '+{minutes} minutes'), is_triggered = 0 WHERE id = ?",
            (agenda_id,),
        )


# ---------- Chat history ----------
def add_chat_message(role: str, content: str):
    with get_db() as conn:
        conn.execute("INSERT INTO chat_histories (role, content) VALUES (?, ?)", (role, content))


def list_chat_history(limit: int = 100):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM chat_histories ORDER BY id ASC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
