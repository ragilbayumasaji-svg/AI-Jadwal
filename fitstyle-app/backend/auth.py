"""
FitStyle Butler - Auth
Password hashing (bcrypt) + session token (JWT).
Level keamanan: dasar tapi benar - password tidak pernah disimpan plain text,
tiap request ke data pribadi wajib bawa token yang valid.
"""
import os
import time
import bcrypt
import jwt
from fastapi import Header, HTTPException

JWT_SECRET = os.environ.get("JWT_SECRET", "ganti-secret-ini-sebelum-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_SECONDS = 60 * 60 * 24 * 30  # token berlaku 30 hari


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_token(user_id: str) -> str:
    payload = {"sub": user_id, "exp": int(time.time()) + JWT_EXPIRE_SECONDS}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get("sub")
    except jwt.PyJWTError:
        return None


def get_current_user_id(authorization: str = Header(None)) -> str:
    """FastAPI dependency - dipakai di semua endpoint yang butuh login.
    Menolak request kalau token kosong/salah/kedaluwarsa, DAN memastikan
    user_id selalu diambil dari token (bukan dari body request user)."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Belum login / token tidak ada")
    token = authorization.split(" ", 1)[1]
    user_id = decode_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Token tidak valid atau sudah kedaluwarsa")
    return user_id
