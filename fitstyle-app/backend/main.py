"""
FitStyle Butler - Backend API
FastAPI + SQLite. Auth pakai email/password + JWT.
Semua endpoint data pribadi WAJIB token - user_id selalu diambil dari token,
tidak pernah dipercaya dari input client (mencegah user A baca data user B).
"""
import re
import uuid
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator
from apscheduler.schedulers.background import BackgroundScheduler

import database as db
from auth import hash_password, verify_password, create_token, get_current_user_id
from schedule_parser import parse_schedule, detect_event_type
from outfit_engine import recommend_outfit, outfit_summary_text, build_reference_links
from push_service import send_push
from llm_service import get_ai_response

app = FastAPI(title="FitStyle Butler API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO production: ganti ke domain frontend asli kamu
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_FACE_SHAPES = {"oval", "square", "round", "oblong", "diamond", "heart"}
VALID_SKIN_TONES = {"warm", "cool", "neutral"}


# ---------- Schemas ----------
class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def valid_email(cls, v):
        if not EMAIL_RE.match(v):
            raise ValueError("Format email tidak valid")
        return v

    @field_validator("password")
    @classmethod
    def valid_password(cls, v):
        if len(v) < 6:
            raise ValueError("Password minimal 6 karakter")
        return v

    @field_validator("name")
    @classmethod
    def valid_name(cls, v):
        if len(v.strip()) < 2:
            raise ValueError("Nama minimal 2 karakter")
        return v


class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdateRequest(BaseModel):
    name: str | None = None
    face_shape: str
    skin_tone: str
    height_cm: int
    weight_kg: int

    @field_validator("face_shape")
    @classmethod
    def valid_face(cls, v):
        if v.lower() not in VALID_FACE_SHAPES:
            raise ValueError(f"face_shape harus salah satu dari: {', '.join(VALID_FACE_SHAPES)}")
        return v.lower()

    @field_validator("skin_tone")
    @classmethod
    def valid_tone(cls, v):
        if v.lower() not in VALID_SKIN_TONES:
            raise ValueError(f"skin_tone harus salah satu dari: {', '.join(VALID_SKIN_TONES)}")
        return v.lower()

    @field_validator("height_cm")
    @classmethod
    def valid_height(cls, v):
        if not (100 <= v <= 250):
            raise ValueError("Tinggi badan tidak masuk akal (100-250cm)")
        return v

    @field_validator("weight_kg")
    @classmethod
    def valid_weight(cls, v):
        if not (25 <= v <= 250):
            raise ValueError("Berat badan tidak masuk akal (25-250kg)")
        return v


class ChatRequest(BaseModel):
    message: str


class SubscriptionKeys(BaseModel):
    p256dh: str
    auth: str


class SubscribeRequest(BaseModel):
    endpoint: str
    keys: SubscriptionKeys


class AgendaCreateRequest(BaseModel):
    event_name: str
    event_type: str = "casual"
    event_datetime: str
    recommended_outfit: str = ""


def _public_user(user: dict) -> dict:
    """Jangan pernah kirim password_hash ke client."""
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "face_shape": user.get("face_shape"),
        "skin_tone": user.get("skin_tone"),
        "height_cm": user.get("height_cm"),
        "weight_kg": user.get("weight_kg"),
        "profile_complete": bool(user.get("face_shape") and user.get("skin_tone")),
    }


# ---------- Lifecycle ----------
@app.on_event("startup")
def startup():
    db.init_db()
    scheduler = BackgroundScheduler()
    scheduler.add_job(check_and_notify, "interval", seconds=60)
    scheduler.start()


def check_and_notify():
    due = db.due_agendas(window_minutes=30)
    for agenda in due:
        subs = db.get_subscriptions_for_user(agenda["user_id"])
        for sub in subs:
            send_push(
                sub,
                title=f"⏰ Waktunya siap-siap: {agenda['event_name']}",
                body=f"{agenda['event_datetime']} — outfit: {agenda['recommended_outfit']}",
            )
        db.mark_notified(agenda["id"])


# ---------- Auth Routes ----------
@app.get("/")
def read_root():
    return {"status": "ok", "message": "FitStyle Butler API Running"}


@app.post("/auth/register")
def register(req: RegisterRequest):
    if db.get_user_by_email(req.email):
        raise HTTPException(status_code=409, detail="Email sudah terdaftar, coba login.")
    user_id = db.create_user(req.email, hash_password(req.password), req.name)
    token = create_token(user_id)
    return {"token": token, "user": _public_user(db.get_user(user_id))}


@app.post("/auth/login")
def login(req: LoginRequest):
    user = db.get_user_by_email(req.email)
    if not user or not verify_password(req.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Email atau password salah")
    token = create_token(user["id"])
    return {"token": token, "user": _public_user(user)}


# ---------- Profile Routes ----------
@app.get("/profile")
def get_profile(user_id: str = Depends(get_current_user_id)):
    user = db.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan")
    return _public_user(user)


@app.put("/profile")
def update_profile(req: ProfileUpdateRequest, user_id: str = Depends(get_current_user_id)):
    db.update_profile(user_id, req.face_shape, req.skin_tone, req.height_cm, req.weight_kg, req.name)
    return _public_user(db.get_user(user_id))


@app.delete("/profile")
def delete_account(user_id: str = Depends(get_current_user_id)):
    db.delete_user_cascade(user_id)
    return {"status": "deleted"}


# ---------- Chat ----------
@app.post("/chat")
def chat_endpoint(req: ChatRequest, user_id: str = Depends(get_current_user_id)):
    user = db.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User tidak ditemukan")
    if not user.get("face_shape"):
        raise HTTPException(status_code=400, detail="Lengkapi profil dulu (bentuk wajah, warna kulit, tinggi, berat) sebelum chat.")

    name = user.get("name", "Kamu")
    schedule = parse_schedule(req.message)
    event_type = schedule["event_type"] if schedule else detect_event_type(req.message)

    outfit = recommend_outfit(user, event_type)
    references = build_reference_links(event_type, outfit)

    agenda_payload = None
    if schedule:
        agenda_id = str(uuid.uuid4())
        outfit_summary = outfit_summary_text(outfit)
        db.create_agenda(
            agenda_id=agenda_id,
            user_id=user_id,
            event_name=schedule["event_name"],
            event_type=schedule["event_type"],
            event_datetime_iso=schedule["event_datetime"].strftime("%Y-%m-%d %H:%M:%S"),
            outfit_summary=outfit_summary,
        )
        agenda_payload = {
            "id": agenda_id,
            "event": schedule["event_name"],
            "datetime": schedule["event_datetime"].strftime("%Y-%m-%d %H:%M"),
            "outfit_summary": outfit_summary,
        }

    reply, ai_provider = _generate_reply(user, req.message, event_type, outfit, agenda_payload)

    return {
        "reply": reply,
        "outfit": outfit,
        "references": references,
        "agenda": agenda_payload,
        "ai_provider": ai_provider,  # buat debugging - tau provider mana yang kepake ("gemini"/"groq"/"claude"/"fallback")
    }


def _generate_reply(user: dict, message: str, event_type: str, outfit: dict, agenda_payload):
    """
    Coba generate balasan pakai LLM (Gemini -> Groq -> Claude), yang beneran
    mempertimbangkan tinggi/berat/bentuk wajah/warna kulit user - bukan cuma
    template statis. Kalau ketiga provider gagal (API key belum diisi, quota
    habis semua, dll), turun ke balasan rule-based supaya user tetap dapat respons.
    """
    name = user.get("name", "Kamu")
    height = user.get("height_cm")
    weight = user.get("weight_kg")
    face_shape = user.get("face_shape")
    skin_tone = user.get("skin_tone")

    system_prompt = (
        "Kamu adalah FitStyle Butler, asisten gaya pribadi yang santai, hangat, dan perhatian. "
        "Jawab SELALU dalam Bahasa Indonesia, gaya ngobrol santai, maksimal 3-4 kalimat pendek. "
        f"Data fisik user: tinggi {height}cm, berat {weight}kg, bentuk wajah {face_shape}, warna kulit {skin_tone}. "
        f"Sistem sudah menghitung rekomendasi outfit ini: {outfit}. "
        "Tugas kamu: tulis balasan yang menyebutkan SECARA SPESIFIK bagaimana tinggi/berat/postur "
        "tubuh user memengaruhi pilihan outfit ini (misal: kenapa potongan/warna tertentu cocok "
        "buat tinggi/berat segitu), dengan nada percaya diri dan suportif. "
        "JANGAN ulangi seluruh detail outfit kata per kata (itu sudah ditampilkan terpisah di UI). "
        "Kalau user menyebutkan jadwal/acara, sebutkan singkat bahwa itu sudah dicatat di agenda."
    )

    agenda_note = ""
    if agenda_payload:
        agenda_note = f" (Sudah dicatat di agenda: {agenda_payload['event']} pada {agenda_payload['datetime']}.)"

    try:
        result = get_ai_response(message + agenda_note, system_prompt)
        return result["text"], result["provider"]
    except Exception as exc:
        # Semua provider AI gagal -> fallback ke balasan rule-based, jangan sampai user ga dapat respons
        return _compose_reply_fallback(name, event_type, agenda_payload), "fallback"


def _compose_reply_fallback(name: str, event_type: str, agenda_payload) -> str:
    """Balasan cadangan rule-based - dipakai kalau Gemini, Groq, DAN Claude semua gagal."""
    event_label = {
        "first_date": "first date",
        "formal": "acara formal",
        "casual": "acara santai",
        "sporty": "sesi olahraga",
    }.get(event_type, "acara kamu")

    reply = f"Siap, {name}. Ini rekomendasi outfit buat {event_label} kamu — cek detail haircut, top, bottom, sepatu, dan aksesorinya di bawah ya."
    if agenda_payload:
        reply += f" Sudah aku catat juga di agenda: {agenda_payload['event']} pada {agenda_payload['datetime']}, nanti aku ingetin sebelum waktunya."
    return reply


# ---------- Agendas ----------
@app.get("/agendas")
def get_agendas(user_id: str = Depends(get_current_user_id)):
    return db.list_agendas(user_id)


@app.post("/agendas")
def create_agenda_manual(req: AgendaCreateRequest, user_id: str = Depends(get_current_user_id)):
    agenda_id = str(uuid.uuid4())
    db.create_agenda(
        agenda_id=agenda_id,
        user_id=user_id,
        event_name=req.event_name,
        event_type=req.event_type,
        event_datetime_iso=req.event_datetime,
        outfit_summary=req.recommended_outfit,
    )
    return {"id": agenda_id, "status": "created"}


@app.delete("/agendas/{agenda_id}")
def remove_agenda(agenda_id: str, user_id: str = Depends(get_current_user_id)):
    db.delete_agenda(agenda_id, user_id)
    return {"status": "deleted"}


# ---------- Push ----------
@app.post("/subscribe")
def subscribe(req: SubscribeRequest, user_id: str = Depends(get_current_user_id)):
    db.save_subscription(user_id, req.endpoint, req.keys.p256dh, req.keys.auth)
    return {"status": "subscribed"}
