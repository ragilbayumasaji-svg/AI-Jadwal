# FitStyle Butler — Panduan Deploy

Isi paket ini:
```
fitstyle-app/
├── backend/     → FastAPI + SQLite (chat AI, deteksi jadwal, agenda, push notif)
└── frontend/    → Next.js + Tailwind (chat UI, PWA, sidebar agenda)
```

Server yang sudah kepakai di kode ini (ganti sesuai server kamu):
- Frontend: `http://103.250.10.123:3000`
- Backend: `http://103.250.10.123:8000`

---

## 1. Jalankan Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# WAJIB isi JWT_SECRET di .env, generate dengan:
python3 -c "import secrets; print(secrets.token_hex(32))"
# (VAPID key diisi belakangan di langkah 3, kalau mau push notification)
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Database SQLite (`fitstyle_butler.db`) auto-generate saat pertama kali run — kosong,
tidak ada user dummy. User baru dibuat lewat halaman Daftar di frontend.

Cek jalan: buka `http://SERVER_KAMU:8000/` → harus muncul `{"status":"ok", ...}`

---

## 2. Jalankan Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local
# edit .env.local: isi NEXT_PUBLIC_API_BASE sesuai alamat backend kamu
npm run build
npm start          # atau: npm run dev (buat development)
```

---

## 3. Aktifkan Push Notification (opsional tapi direkomendasikan)

⚠️ **PENTING:** Web Push & Service Worker **cuma jalan di HTTPS atau `localhost`**.
Kalau kamu akses lewat `http://IP:PORT` biasa (seperti di screenshot awal), browser
akan DIAM-DIAM menolak registrasi service worker — notifikasi nggak akan pernah nyala.
Solusi: pasang domain + SSL gratis (Caddy/Nginx + Let's Encrypt, atau Cloudflare Tunnel).

**Generate VAPID key pair** (sekali saja):
```bash
pip install py-vapid --break-system-packages
vapid --gen
```
Ini bikin 2 file: `private_key.pem` dan `public_key.pem`. Ambil key-nya:
```bash
python3 -c "
from py_vapid import Vapid
v = Vapid.from_file('private_key.pem')
print('PRIVATE (base64url):', v.private_pem())
"
```
Cara paling gampang sebenarnya pakai tool `web-push` dari Node:
```bash
npx web-push generate-vapid-keys
```
Output-nya langsung berupa `Public Key` dan `Private Key` siap pakai.

Lalu isi:
- `backend/.env` → `VAPID_PRIVATE_KEY=...`
- `frontend/.env.local` → `NEXT_PUBLIC_VAPID_PUBLIC_KEY=...` (pakai yang PUBLIC)

Restart backend & frontend setelah isi env.

Begitu user buka web (via HTTPS) dan izinkan notifikasi, browser subscribe otomatis.
Backend cek tiap 60 detik — kalau ada agenda yang mulai <30 menit lagi, push notif
langsung dikirim ke device user, **walau tab/browser sudah ditutup** (selama browser
masih running di background, device nyala & terhubung internet).

---

## 4. Cara Pakai

1. Buka web → **Daftar** (nama, email, password min. 6 karakter)
2. Langsung diarahkan ke **Lengkapi Profil** — isi bentuk wajah, warna kulit, tinggi, berat sendiri
3. Masuk ke chat, coba tanya rekomendasi outfit

Contoh kalimat yang otomatis dideteksi jadi agenda + rekomendasi outfit:
- "besok jam 7 malam ada first date di cafe outdoor"
- "tanggal 25 agustus jam 9 pagi ada interview kerja"
- "lusa jam 3 sore mau nongkrong santai sama temen"

Kalau kalimat nggak nyebut jam sama sekali (misal "aku mau outfit formal"), Butler
tetap kasih rekomendasi outfit + reference link, tapi **tidak** disimpan sebagai
agenda (karena nggak ada waktu buat diingetin).

Profil bisa diedit kapan saja lewat tombol **Edit Profil** di sidebar. Tombol
**Hapus Akun Permanen** menghapus semua data (profil, agenda, subscription push)
tanpa bisa dikembalikan.

---

## 5. Struktur Database

```sql
users (id, email, password_hash, name, face_shape, skin_tone, height_cm, weight_kg, created_at)
agendas (id, user_id, event_name, event_type, event_datetime, recommended_outfit, is_notified)
push_subscriptions (id, user_id, endpoint, p256dh, auth, created_at)
```

User dibuat sendiri lewat halaman Daftar (`POST /auth/register`) — tidak ada data dummy.

## 5b. Soal Keamanan Data (level yang sudah diimplementasi)

- Password **di-hash pakai bcrypt**, tidak pernah disimpan atau dikirim balik plain text
- Semua endpoint data pribadi (`/chat`, `/agendas`, `/profile`, `/subscribe`) **wajib token JWT**
  yang valid — `user_id` **selalu** diambil dari token, tidak pernah dipercaya dari input client,
  jadi user A tidak bisa baca/tulis/hapus data user B walau tahu ID-nya
- Endpoint `/profile` (GET) tidak pernah mengembalikan `password_hash` ke client
- User bisa hapus akunnya sendiri kapan saja (`DELETE /profile`), datanya beneran dihapus dari DB
- **Yang BELUM ada** (pertimbangkan kalau produknya makin serius/publik): rate limiting anti
  brute-force login, verifikasi email, refresh token / logout-semua-device, enkripsi kolom
  sensitif di database (saat ini disimpan plain di SQLite, jadi siapa pun yang punya akses
  langsung ke server/file `.db` tetap bisa baca data profil — hanya endpoint API-nya yang terkunci)

---

## 6. Kalau Mau Upgrade ke AI Beneran (bukan rule-based)

✅ **Sudah diupgrade** — chat sekarang pakai **Multi-LLM Fallback System**:
Gemini (`gemini-2.5-flash`) → Groq (`llama-3.3-70b-versatile`) → Claude (`claude-haiku-4-5-20251001`).

Cara aktifkan:
1. Isi minimal **satu** dari `GEMINI_API_KEY`, `GROQ_API_KEY`, `CLAUDE_API_KEY` di `backend/.env`
2. Kalau Gemini kena rate limit (HTTP 429) atau error apa pun, otomatis lempar ke Groq,
   lalu Claude, tanpa perlu restart server
3. Kalau **ketiganya kosong atau ketiganya gagal**, sistem tetap jalan — jatuh ke balasan
   rule-based statis (biar user tetap dapat respons, bukan error 500)
4. Response `/chat` sekarang punya field tambahan `"ai_provider"` — isinya `"gemini"`,
   `"groq"`, `"claude"`, atau `"fallback"`, berguna buat cek provider mana yang kepake

**Penting soal ekstraksi jadwal & tanggal:** ini TETAP pakai `schedule_parser.py` (regex),
BUKAN diserahkan ke LLM. Alasannya: LLM gampang halusinasi format tanggal/jam, sementara
regex yang sudah teruji itu 100% deterministik. Yang diganti ke LLM cuma **teks balasannya**
saja — supaya beneran mempertimbangkan tinggi/berat/bentuk wajah user, bukan template kaku.

Dapatkan API key gratis di:
- Gemini: https://aistudio.google.com/apikey
- Groq: https://console.groq.com/keys
- Claude (Anthropic): https://console.anthropic.com/settings/keys

---

## Troubleshooting Cepat

| Gejala | Penyebab umum |
|---|---|
| Tombol Kirim ga jalan | Backend belum nyala / CORS blocked / `NEXT_PUBLIC_API_BASE` salah |
| Notifikasi ga pernah muncul | Belum HTTPS, atau VAPID key belum diisi |
| Chat balas "Gagal terhubung ke Backend" | Cek `uvicorn` masih running & port 8000 kebuka di firewall |
| Agenda ga muncul di sidebar | Pesan yang dikirim ga nyebut "jam ..." secara eksplisit |
