"""
FitStyle Butler - Schedule Parser
Deteksi tanggal & jam dari kalimat bebas Bahasa Indonesia.
Ini pendekatan rule-based (regex + kamus kata), TANPA API key / LLM eksternal.
Cukup buat pola umum: "besok jam 7 malam", "tanggal 25 agustus jam 9 pagi", dll.
"""
import re
from datetime import datetime, timedelta

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Asia/Jakarta")
except Exception:
    TZ = None

MONTHS = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6,
    "juli": 7, "agustus": 8, "september": 9, "oktober": 10, "november": 11, "desember": 12,
}

RELATIVE_DAYS = {
    "hari ini": 0,
    "malam ini": 0,
    "nanti": 0,
    "besok": 1,
    "besok pagi": 1,
    "besok siang": 1,
    "besok malam": 1,
    "lusa": 2,
    "minggu depan": 7,
}

EVENT_KEYWORDS = {
    "first_date": ["first date", "kencan", "date pertama", "ketemu gebetan", "nembak"],
    "formal": ["meeting", "rapat", "interview", "wawancara", "kondangan", "nikahan", "wedding", "kerja", "kantor", "presentasi", "seminar"],
    "sporty": ["gym", "olahraga", "lari", "futsal", "badminton", "workout"],
    "casual": ["nongkrong", "hangout", "santai", "jalan-jalan", "main", "kumpul", "reuni"],
}

EVENT_NAMES = {
    "first_date": "First Date",
    "formal": "Acara Formal",
    "sporty": "Sesi Olahraga",
    "casual": "Hangout Santai",
}

TIME_PATTERN = re.compile(
    r"jam\s+(\d{1,2})([.:](\d{2}))?\s*(pagi|siang|sore|malam)?", re.IGNORECASE
)
DATE_PATTERN = re.compile(
    r"tanggal\s+(\d{1,2})(?:\s+(\w+))?|(\d{1,2})\s+(" + "|".join(MONTHS.keys()) + r")",
    re.IGNORECASE,
)


def _convert_hour(hour: int, period: str | None) -> int:
    if period is None:
        return hour
    period = period.lower()
    if period == "pagi":
        return 0 if hour == 12 else hour
    # siang / sore / malam -> asumsikan PM
    if hour < 12:
        return hour + 12
    return hour


def detect_event_type(text: str) -> str:
    text_l = text.lower()
    for etype, keywords in EVENT_KEYWORDS.items():
        for kw in keywords:
            if kw in text_l:
                return etype
    return "casual"


def parse_schedule(text: str, now: datetime | None = None):
    """
    Return dict {event_datetime: datetime, event_type: str, event_name: str} kalau
    kalimat mengandung indikasi jadwal (jam disebut). None kalau tidak ada.
    """
    text_l = text.lower()
    if now is None:
        now = datetime.now(TZ) if TZ else datetime.now()

    time_match = TIME_PATTERN.search(text_l)
    if not time_match:
        return None  # tanpa jam disebut, kita anggap bukan permintaan jadwal

    hour = int(time_match.group(1))
    minute = int(time_match.group(3)) if time_match.group(3) else 0
    period = time_match.group(4)
    hour = _convert_hour(hour, period)

    # cari hari relatif dulu (besok, lusa, dll) - urutkan by longest match
    day_offset = None
    for phrase in sorted(RELATIVE_DAYS.keys(), key=len, reverse=True):
        if phrase in text_l:
            day_offset = RELATIVE_DAYS[phrase]
            break

    target_date = None
    date_match = DATE_PATTERN.search(text_l)
    if date_match:
        if date_match.group(1):  # "tanggal N [bulan]"
            day = int(date_match.group(1))
            month_name = date_match.group(2)
            month = MONTHS.get(month_name, now.month) if month_name else now.month
        else:  # "N bulan"
            day = int(date_match.group(3))
            month = MONTHS[date_match.group(4)]
        year = now.year
        try:
            target_date = now.replace(year=year, month=month, day=day)
            if target_date.date() < now.date():
                target_date = target_date.replace(year=year + 1)
        except ValueError:
            target_date = None

    if target_date is None:
        offset = day_offset if day_offset is not None else 0
        target_date = now + timedelta(days=offset)

    event_dt = target_date.replace(hour=hour, minute=minute, second=0, microsecond=0)

    # kalau waktunya sudah lewat hari ini dan tidak ada indikasi hari eksplisit -> geser ke besok
    if day_offset is None and not date_match and event_dt < now:
        event_dt = event_dt + timedelta(days=1)

    event_type = detect_event_type(text_l)
    event_name = EVENT_NAMES.get(event_type, "Acara")

    return {
        "event_datetime": event_dt,
        "event_type": event_type,
        "event_name": event_name,
    }
