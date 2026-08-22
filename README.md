# FitStyle Butler v2 — Personal AI Assistant (PWA)

Versi ini **single-user** (tanpa login/akun) — didesain buat 1 majikan per instalasi,
persis kayak asisten pribadi di HP kamu sendiri.

```
fitstyle-butler-v2/
├── backend/     → FastAPI + SQLite (database.db)
└── frontend/    → Next.js + next-pwa + Tailwind (dark mode chat + alarm)
```

---

## 1. Jalankan Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

`database.db` auto-generate saat pertama run (kosong — profil diisi lewat frontend
saat pertama kali buka). Cek jalan: buka `http://SERVER_KAMU:8000/` → `{"status":"ok",...}`

---

## 2. Jalankan Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local
# edit .env.local -> isi NEXT_PUBLIC_API_BASE sesuai alamat backend kamu
npm run build      # next-pwa generate service worker otomatis saat build
npm start
```

⚠️ Mode `npm run dev` **sengaja mematikan PWA** (best practice next-pwa, biar cache
gak ganggu development). Buat coba install-ability & alarm real, wajib `npm run build && npm start`.

---

## 3. Cara Pakai

1. Buka web pertama kali → isi **nama panggilan, gender, gaya favorit** (kasual/formal/streetwear/minimalis)
2. Browser bakal minta izin Notifikasi — klik **Allow**
3. Chat bebas, contoh:
   - "besok jam 7 malam ada first date di cafe outdoor"
   - "tanggal 25 agustus jam 9 pagi ada interview kerja"
   - "lusa jam 3 sore mau nongkrong santai sama temen"
4. Butler otomatis kasih: outfit breakdown (sesuai gender+gaya favorit+jenis acara),
   checklist barang bawaan, link referensi Pinterest/TikTok/Instagram, dan simpan ke agenda
5. Pas waktunya tiba (dicek tiap 15 detik selama tab/app kebuka): **alarm bunyi otomatis**
   (beep digenerate langsung di browser, gak perlu file audio) + muncul modal dengan
   tombol **Matikan Alarm** / **Snooze 10 Menit**

### Kenapa alarm ini beda dari sistem "push notification" yang lama?

Alarm di versi ini **cuma butuh tab/app kebuka** (gak perlu HTTPS/VAPID/Service Worker
push kayak versi sebelumnya) — jauh lebih simpel dan reliable buat kebutuhan single-user.
Konsekuensinya: kalau tab/app ditutup total, alarm gak bunyi. Untuk pemakaian sehari-hari,
install sebagai PWA (tombol "Add to Home Screen" / "Install App" di browser) dan biarkan
running di background HP — alarm tetap bunyi selama app-nya belum di-force-close.

---

## 4. Install sebagai App (PWA)

- **Android (Chrome):** buka web → menu (⋮) → "Add to Home screen" / "Install app"
- **iOS (Safari):** buka web → tombol Share → "Add to Home Screen"
- **Desktop (Chrome/Edge):** ikon install muncul di address bar

Setelah diinstall, ikon FitStyle Butler muncul kayak app native, buka full-screen
tanpa address bar browser.

---

## 5. Struktur Database

```sql
users (id [selalu 1], nama_panggilan, gender, style_pref, updated_at)
agendas (id, judul, event_type, waktu, outfit [json], barang_bawaan [json], is_triggered)
chat_histories (id, role, content, created_at)
```

Karena single-user, tabel `users` cuma pernah punya 1 baris (id dikunci ke `1`).

---

## 6. Endpoint API

| Method | Path | Keterangan |
|---|---|---|
| GET | `/profile` | Ambil profil majikan |
| PUT | `/profile` | Simpan/update profil |
| POST | `/chat` | Kirim pesan, dapat outfit+checklist+agenda otomatis |
| GET | `/chat/history` | Riwayat chat |
| GET | `/agendas` | List semua agenda |
| POST | `/agendas` | Tambah agenda manual |
| PUT | `/agendas/{id}` | Update agenda |
| DELETE | `/agendas/{id}` | Hapus agenda |
| POST | `/agendas/{id}/dismiss` | Matikan alarm (set is_triggered=true) |
| POST | `/agendas/{id}/snooze` | Snooze (default 10 menit) |

---

## 7. Kalau Nanti Mau Naik Level

- **Multi-user / login (email+password + JWT)** — sudah pernah dibangun di versi
  sebelumnya (folder `fitstyle-app` kalau masih ada), tinggal digabung kalau perlu
  banyak orang pakai app yang sama dari 1 server.
- **Bentuk tubuh** sebagai field tambahan di profil (quiz silhouette self-select:
  rectangle/triangle/hourglass/dll), tinggal tambah field baru + lookup table di
  `outfit_engine.py`, pola persis kayak `gender`+`style_pref` sekarang.
- **Cuaca otomatis** — checklist barang bawaan bisa dibikin lebih pintar kalau
  ditambah API cuaca (misal OpenWeatherMap) buat saran bawa payung/jaket.

---

## Troubleshooting Cepat

| Gejala | Penyebab umum |
|---|---|
| Chat balas "Lengkapi profil dulu" terus | Belum isi onboarding, atau `database.db` ke-reset |
| Alarm ga bunyi padahal waktu udah lewat | Tab/app keburu ditutup — buka lagi, alarm langsung bunyi begitu polling jalan |
| Notifikasi ga muncul (cuma alarm bunyi) | Browser belum kasih izin — cek ikon 🔔 di sidebar, klik ulang kalau perlu |
| Install app ga muncul opsinya | Coba akses via HTTPS/domain (beberapa browser lebih strict), atau pastikan sudah `npm run build` bukan `npm run dev` |
