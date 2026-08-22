from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
import os
import re
from typing import Optional, List

app = FastAPI(title="FitStyle Butler Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "fitstyle.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_email TEXT NOT NULL,
            time_str TEXT NOT NULL,
            activity TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

init_db()

class ChatRequest(BaseModel):
    message: str
    user_email: Optional[str] = "guest@fitstyle.local"

@app.get("/")
def read_root():
    return {"status": "ok", "message": "FitStyle Butler API Database Active"}

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    text = req.message.lower().strip()
    user_email = req.user_email or "guest@fitstyle.local"

    time_match = re.search(r'(\d{1,2})[:.](\d{2})', text)
    
    if time_match:
        hours = time_match.group(1).zfill(2)
        minutes = time_match.group(2)
        time_str = f"{hours}:{minutes}"
        
        activity = text
        for prefix in ["ingetin", "ingatkan", "ingetin jam", "ingatkan jam", "jam"]:
            activity = re.sub(rf'^{prefix}\s*\d{{1,2}}[:.]\d{{2}}\s*', '', activity, flags=re.IGNORECASE)
        
        activity = activity.strip().capitalize()
        if not activity:
            activity = "Pengingat Jadwal"

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO reminders (user_email, time_str, activity) VALUES (?, ?, ?)",
            (user_email, time_str, activity)
        )
        conn.commit()
        conn.close()

        reply = f"Siap Bos! Pengingat untuk '{activity}' jam {time_str} sudah saya simpan permanen ke database."
        return {"reply": reply, "reminder_set": True, "time_str": time_str, "activity": activity}

    return {
        "reply": f"Butler siap! Katakan saja instruksi seperti 'ingetin jam 14:30 beli makan', nanti saya simpan aman.",
        "reminder_set": False
    }

@app.get("/reminders/{user_email}")
def get_reminders(user_email: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, time_str, activity FROM reminders WHERE user_email = ? ORDER BY id DESC", (user_email,))
    rows = cursor.fetchall()
    conn.close()

    reminders = [{"id": str(r[0]), "time_str": r[1], "activity": r[2]} for r in rows]
    return {"reminders": reminders}
