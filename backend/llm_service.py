import re
from datetime import datetime, timedelta

def parse_indonesian_time(text: str) -> str:
    msg = text.lower()
    
    # Check format HH:MM / HH.MM
    exact_time = re.search(r'(\d{1,2})[:.](\d{2})', msg)
    if exact_time:
        hour, minute = int(exact_time.group(1)), int(exact_time.group(2))
        return f"{hour:02d}:{minute:02d}"

    # Check "jam X" + kata kunci waktu
    time_word = re.search(r'jam\s*(\d{1,2})', msg)
    if time_word:
        hour = int(time_word.group(1))
        if "malam" in msg or "sore" in msg or "siang" in msg:
            if hour < 12:
                hour += 12
        elif "pagi" in msg:
            if hour == 12:
                hour = 0
        return f"{hour:02d}:00"

    # Fallback jika hanya menyebut kata jam tanpa angka
    return "19:00" if "malam" in msg else "12:00"

async def generate_outfit_recommendation(message: str):
    msg_lower = message.lower()
    
    keywords = ["ingetin", "ingat", "remind", "jadwal", "agenda", "jam"]
    if any(k in msg_lower for k in keywords):
        extracted_time = parse_indonesian_time(message)
        
        # Ekstrak deskripsi kegiatan
        activity_text = message
        cleanup_patterns = [
            r'ingetin\s*gw', r'ingetin\s*nanti', r'ingetin', r'ingat',
            r'jam\s*\d{1,2}', r'malam', r'siang', r'pagi', r'sore', r'nanti', r'besok'
        ]
        for pattern in cleanup_patterns:
            activity_text = re.sub(pattern, "", activity_text, flags=re.IGNORECASE).strip()
            
        if not activity_text or len(activity_text) < 2:
            activity_text = "Kegiatan Pengingat"
            
        return {
            "reply": f"Siap, bos! Pengingat diset untuk jam {extracted_time} ({activity_text}).",
            "intent": "agenda",
            "agenda_time": extracted_time,
            "activity": activity_text
        }
    
    return {
        "reply": "Rekomendasi outfit santai: Kaos hitam polos dipadu dengan celana chino cokelat.",
        "intent": "outfit",
        "outfit": {
            "top": "Kaos Hitam Oversized",
            "bottom": "Celana Chino Cokelat"
        }
    }
