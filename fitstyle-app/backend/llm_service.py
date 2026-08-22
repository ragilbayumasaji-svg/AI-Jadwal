"""
FitStyle Butler - Multi-LLM Fallback Service
Urutan coba: Gemini -> Groq -> Claude. Kalau satu provider error atau kena
rate limit (HTTP 429), otomatis lempar ke provider berikutnya.

Catatan model:
- gemini-2.5-flash          -> sesuai request
- llama-3.3-70b-versatile   -> sesuai request (via Groq)
- claude-haiku-4-5-20251001 -> versi terbaru dari "Claude 3.5 Haiku" yang diminta.
  "claude-3-5-haiku" sudah bukan model aktif; string resmi sekarang pakai format ini.
"""
import os
import logging

logger = logging.getLogger("llm_service")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
CLAUDE_API_KEY = os.environ.get("CLAUDE_API_KEY", "")

GEMINI_MODEL = "gemini-2.5-flash"
GROQ_MODEL = "llama-3.3-70b-versatile"
CLAUDE_MODEL = "claude-haiku-4-5-20251001"


def _call_gemini(prompt: str, system_prompt: str) -> str:
    from google import genai

    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY belum diset")

    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=f"{system_prompt}\n\nPesan user: {prompt}",
    )
    text = getattr(response, "text", None)
    if not text:
        raise RuntimeError("Gemini mengembalikan respons kosong")
    return text.strip()


def _call_groq(prompt: str, system_prompt: str) -> str:
    from groq import Groq

    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY belum diset")

    client = Groq(api_key=GROQ_API_KEY)
    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        max_tokens=400,
        temperature=0.7,
    )
    content = completion.choices[0].message.content
    if not content:
        raise RuntimeError("Groq mengembalikan respons kosong")
    return content.strip()


def _call_claude(prompt: str, system_prompt: str) -> str:
    import anthropic

    if not CLAUDE_API_KEY:
        raise RuntimeError("CLAUDE_API_KEY belum diset")

    client = anthropic.Anthropic(api_key=CLAUDE_API_KEY)
    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=400,
        system=system_prompt,
        messages=[{"role": "user", "content": prompt}],
    )
    if not message.content:
        raise RuntimeError("Claude mengembalikan respons kosong")
    return message.content[0].text.strip()


def _is_rate_limited(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None) or getattr(exc, "http_status", None)
    if status == 429:
        return True
    msg = str(exc).lower()
    return "429" in msg or "rate limit" in msg or "quota" in msg or "resource_exhausted" in msg


def get_ai_response(prompt: str, system_prompt: str = "") -> dict:
    """
    Fungsi pembungkus utama. Coba Gemini dulu -> Groq -> Claude.
    Return: {"text": "...", "provider": "gemini" | "groq" | "claude"}
    Kalau ketiganya gagal, raise RuntimeError (caller wajib punya fallback sendiri,
    misal balasan rule-based, biar user tetap dapat respons).
    """
    providers = [
        ("gemini", _call_gemini),
        ("groq", _call_groq),
        ("claude", _call_claude),
    ]
    last_error = None

    for name, fn in providers:
        try:
            text = fn(prompt, system_prompt)
            return {"text": text, "provider": name}
        except Exception as exc:
            last_error = exc
            reason = "rate limit / kuota habis" if _is_rate_limited(exc) else f"error: {exc}"
            logger.warning(f"[llm_service] Provider '{name}' gagal ({reason}), coba provider berikutnya...")
            continue

    raise RuntimeError(f"Semua provider AI gagal (Gemini, Groq, Claude). Error terakhir: {last_error}")
