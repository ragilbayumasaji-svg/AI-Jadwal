"""
FitStyle Butler - Outfit Recommendation Engine
Rule-based, dicocokkan ke face_shape + skin_tone + event_type.
"""

HAIRCUT_BY_FACE = {
    "oval": "Textured crop atau side part rapi — hampir semua model cocok buat kamu",
    "square": "Layer lembut di atas, hindari flat-top biar garis rahang tidak makin tegas",
    "round": "Quiff atau pompadour tipis dengan volume di atas biar wajah kelihatan lebih panjang",
    "oblong": "Crop dengan volume di samping + poni, hindari model terlalu tinggi di atas",
    "diamond": "Side-swept fringe, hindari cukur super pendek di samping",
    "heart": "Volume di samping + poni menyamping buat menyeimbangkan dahi",
}
DEFAULT_HAIRCUT = "Medium fade dengan sedikit tekstur di atas, aman untuk semua bentuk wajah"

COLOR_BY_TONE = {
    "warm": "earth tone (olive, mustard, rust, coklat tan)",
    "cool": "jewel tone (navy, emerald, burgundy, abu dingin)",
    "neutral": "hampir semua warna aman — main monokrom atau pastel juga oke",
}
DEFAULT_COLOR = "warna netral seperti navy atau charcoal"

OUTFIT_BY_EVENT = {
    "first_date": {
        "top": "Polo shirt atau kemeja linen lengan pendek",
        "bottom": "Chino slim fit",
        "shoes": "Sneakers putih atau loafers",
        "accessories": "Jam tangan simple, parfum ringan",
    },
    "formal": {
        "top": "Kemeja lengan panjang, tucked-in",
        "bottom": "Celana bahan / slacks",
        "shoes": "Pantofel kulit",
        "accessories": "Ikat pinggang senada, jam formal",
    },
    "casual": {
        "top": "Kaos premium atau oversize tee",
        "bottom": "Cargo pants atau jeans",
        "shoes": "Sneakers",
        "accessories": "Topi/cap, tote bag kecil",
    },
    "sporty": {
        "top": "Dry-fit shirt",
        "bottom": "Jogger pants",
        "shoes": "Running shoes",
        "accessories": "Sport watch, handuk kecil",
    },
}
DEFAULT_EVENT = "casual"


def recommend_outfit(profile: dict, event_type: str = "casual"):
    face_shape = (profile.get("face_shape") or "").lower()
    skin_tone = (profile.get("skin_tone") or "").lower()

    haircut = HAIRCUT_BY_FACE.get(face_shape, DEFAULT_HAIRCUT)
    color_note = COLOR_BY_TONE.get(skin_tone, DEFAULT_COLOR)
    base = OUTFIT_BY_EVENT.get(event_type, OUTFIT_BY_EVENT[DEFAULT_EVENT])

    return {
        "haircut": haircut,
        "top": f"{base['top']} — palet {color_note}",
        "bottom": base["bottom"],
        "shoes": base["shoes"],
        "accessories": base["accessories"],
    }


def outfit_summary_text(outfit: dict) -> str:
    return f"{outfit['top'].split(' — ')[0]} & {outfit['bottom']}, {outfit['shoes']}"


def build_reference_links(event_type: str, outfit: dict) -> dict:
    keyword_map = {
        "first_date": "first date outfit men",
        "formal": "formal office outfit men",
        "casual": "casual streetwear outfit men",
        "sporty": "gym outfit men",
    }
    keyword = keyword_map.get(event_type, "outfit inspiration men")
    pin_q = keyword.replace(" ", "%20")
    tag = keyword.replace(" ", "")
    return {
        "pinterest": f"https://www.pinterest.com/search/pins/?q={pin_q}",
        "tiktok": f"https://www.tiktok.com/tag/{tag}",
        "instagram": f"https://www.instagram.com/explore/tags/{tag}/",
    }
