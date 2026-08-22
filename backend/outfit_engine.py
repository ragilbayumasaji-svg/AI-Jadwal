"""
FitStyle Butler v2 - Outfit Recommendation Engine
Rule-based, dicocokkan ke gender + style_pref (kasual/formal/streetwear/minimalis) + event_type.
Plus generator checklist barang bawaan.
"""

# style_pref valid values: "kasual", "formal", "streetwear", "minimalis"
OUTFIT_MATRIX = {
    ("pria", "kasual"): {
        "first_date": {"top": "Kemeja linen lengan pendek, warna earth tone", "bottom": "Chino slim fit", "shoes": "Sneakers putih", "accessories": "Jam tangan simple"},
        "formal": {"top": "Kemeja lengan panjang tucked-in", "bottom": "Celana bahan", "shoes": "Pantofel kulit", "accessories": "Ikat pinggang senada"},
        "casual": {"top": "Kaos premium", "bottom": "Jeans", "shoes": "Sneakers", "accessories": "Topi/cap"},
        "sporty": {"top": "Dry-fit shirt", "bottom": "Jogger pants", "shoes": "Running shoes", "accessories": "Sport watch"},
    },
    ("pria", "streetwear"): {
        "first_date": {"top": "Oversize tee + jaket bomber tipis", "bottom": "Cargo pants", "shoes": "Chunky sneakers", "accessories": "Crossbody bag kecil"},
        "formal": {"top": "Turtleneck + blazer oversize", "bottom": "Celana bahan tapered", "shoes": "Chelsea boots", "accessories": "Rantai dompet"},
        "casual": {"top": "Graphic tee oversize", "bottom": "Baggy jeans", "shoes": "Sneakers chunky", "accessories": "Beanie/topi bucket"},
        "sporty": {"top": "Track jacket", "bottom": "Track pants", "shoes": "Retro running shoes", "accessories": "Sling bag"},
    },
    ("pria", "minimalis"): {
        "first_date": {"top": "Kemeja polos warna netral", "bottom": "Celana tapered warna senada", "shoes": "Loafers", "accessories": "Jam tangan tipis"},
        "formal": {"top": "Kemeja putih polos", "bottom": "Celana bahan hitam/navy", "shoes": "Oxford shoes", "accessories": "Ikat pinggang kulit polos"},
        "casual": {"top": "Kaos polos plain", "bottom": "Chino netral", "shoes": "Sneakers putih polos", "accessories": "Tanpa aksesori berlebih"},
        "sporty": {"top": "Plain dry-fit", "bottom": "Jogger polos", "shoes": "Running shoes putih", "accessories": "Sport band minimal"},
    },
    ("pria", "formal"): {
        "first_date": {"top": "Kemeja lengan panjang rapi", "bottom": "Celana bahan", "shoes": "Pantofel", "accessories": "Jam formal, parfum"},
        "formal": {"top": "Jas / blazer + kemeja", "bottom": "Celana bahan formal", "shoes": "Oxford/Derby shoes", "accessories": "Dasi, jam tangan formal"},
        "casual": {"top": "Kemeja casual tucked-in", "bottom": "Chino rapi", "shoes": "Loafers", "accessories": "Jam tangan"},
        "sporty": {"top": "Polo dry-fit", "bottom": "Jogger rapi", "shoes": "Sneakers clean", "accessories": "Sport watch"},
    },
    ("wanita", "kasual"): {
        "first_date": {"top": "Blouse ringan warna pastel", "bottom": "Rok midi atau jeans", "shoes": "Flat shoes/sneakers", "accessories": "Anting kecil, tas mini"},
        "formal": {"top": "Blazer + inner blouse", "bottom": "Rok pensil/celana bahan", "shoes": "Heels rendah", "accessories": "Tas kerja, jam tangan"},
        "casual": {"top": "Kaos/tee casual", "bottom": "Jeans", "shoes": "Sneakers", "accessories": "Tote bag"},
        "sporty": {"top": "Sport bra + jaket ringan", "bottom": "Legging", "shoes": "Running shoes", "accessories": "Scrunchie, botol minum"},
    },
    ("wanita", "streetwear"): {
        "first_date": {"top": "Crop tee + oversize shirt", "bottom": "Wide leg jeans", "shoes": "Chunky sneakers", "accessories": "Layered necklace"},
        "formal": {"top": "Blazer oversize + inner tank", "bottom": "Celana bahan wide", "shoes": "Boots", "accessories": "Earrings statement"},
        "casual": {"top": "Graphic tee", "bottom": "Baggy jeans/cargo skirt", "shoes": "Sneakers chunky", "accessories": "Bucket hat"},
        "sporty": {"top": "Crop sport top", "bottom": "Bike shorts", "shoes": "Training shoes", "accessories": "Sling bag kecil"},
    },
    ("wanita", "minimalis"): {
        "first_date": {"top": "Knit top warna netral", "bottom": "Rok/celana polos", "shoes": "Flat shoes polos", "accessories": "Perhiasan minimal"},
        "formal": {"top": "Blazer polos + inner plain", "bottom": "Celana bahan netral", "shoes": "Pointed flats/heels rendah", "accessories": "Jam tangan simple"},
        "casual": {"top": "Basic tee", "bottom": "Jeans straight", "shoes": "Sneakers putih", "accessories": "Tanpa aksesori berlebih"},
        "sporty": {"top": "Plain sport top", "bottom": "Legging polos", "shoes": "Running shoes putih", "accessories": "Sport band minimal"},
    },
    ("wanita", "formal"): {
        "first_date": {"top": "Blouse elegan", "bottom": "Rok midi", "shoes": "Heels rendah", "accessories": "Clutch kecil, parfum"},
        "formal": {"top": "Blazer + dress formal", "bottom": "(menyatu dengan dress)", "shoes": "Heels", "accessories": "Perhiasan formal, tas kerja"},
        "casual": {"top": "Blouse rapi", "bottom": "Celana bahan", "shoes": "Flat shoes", "accessories": "Tas kecil"},
        "sporty": {"top": "Polo dry-fit", "bottom": "Legging rapi", "shoes": "Sneakers clean", "accessories": "Sport watch"},
    },
}

CHECKLIST_BY_EVENT = {
    "first_date": ["Dompet", "HP + power bank", "Parfum", "Tisu saku", "Permen napas"],
    "formal": ["Dokumen/berkas", "Pulpen", "Kartu nama", "HP + charger", "Map/tas kerja"],
    "casual": ["Botol minum", "Kacamata hitam", "Power bank", "Headset", "Uang tunai secukupnya"],
    "sporty": ["Handuk kecil", "Botol minum", "Baju ganti", "Earphone", "Sandal jepit"],
}


def normalize_gender(gender: str) -> str:
    g = (gender or "").lower()
    if g in ("pria", "male", "cowok", "laki-laki", "l"):
        return "pria"
    if g in ("wanita", "female", "cewek", "perempuan", "p"):
        return "wanita"
    return "pria"  # default aman


def normalize_style(style_pref: str) -> str:
    s = (style_pref or "").lower()
    if s in ("kasual", "casual"):
        return "kasual"
    if s in ("formal",):
        return "formal"
    if s in ("streetwear", "street"):
        return "streetwear"
    if s in ("minimalis", "minimalist"):
        return "minimalis"
    return "kasual"


def recommend_outfit(gender: str, style_pref: str, event_type: str = "casual"):
    g = normalize_gender(gender)
    s = normalize_style(style_pref)
    matrix_key = (g, s)
    event_map = OUTFIT_MATRIX.get(matrix_key, OUTFIT_MATRIX[("pria", "kasual")])
    return event_map.get(event_type, event_map["casual"])


def build_checklist(event_type: str):
    return CHECKLIST_BY_EVENT.get(event_type, CHECKLIST_BY_EVENT["casual"])


def outfit_summary_text(outfit: dict) -> str:
    return f"{outfit['top']} & {outfit['bottom']}, {outfit['shoes']}"


def build_reference_links(event_type: str, gender: str):
    keyword_map = {
        "first_date": "first date outfit",
        "formal": "formal office outfit",
        "casual": "casual streetwear outfit",
        "sporty": "gym outfit",
    }
    g = normalize_gender(gender)
    gender_word = "men" if g == "pria" else "women"
    keyword = f"{keyword_map.get(event_type, 'outfit inspiration')} {gender_word}"
    pin_q = keyword.replace(" ", "%20")
    tag = keyword.replace(" ", "")
    return {
        "pinterest": f"https://www.pinterest.com/search/pins/?q={pin_q}",
        "tiktok": f"https://www.tiktok.com/tag/{tag}",
        "instagram": f"https://www.instagram.com/explore/tags/{tag}/",
    }
