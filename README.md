# LKS CTF Training Lab 2027

Platform latihan Capture The Flag lokal untuk persiapan LKS SMK bidang Cyber Security tingkat Kabupaten/Kota.

## Status proyek

- **Phase 1 — Architecture:** selesai.
- **Phase 2 — Core platform:** selesai dan teruji.
- **Phase 3A — Web Exploitation:** selesai — 15 challenge (5 Easy, 5 Medium, 3 Hard, 2 Expert), termasuk 10 lab Docker terisolasi, verifier otomatis, dokumentasi, dan pengujian.
- **Phase 3B–3F:** kategori lain belum dimulai.

Phase 2 mencakup backend FastAPI, database SQLite dengan migrasi Alembic, autentikasi lokal, API challenge, validasi flag, hint bertahap, file download, review setelah solved, dashboard, scoreboard, dan frontend React untuk seluruh alur inti.

## Rancangan

- 6 kategori: Web Exploitation, Digital Forensics, Cryptography, Reverse Engineering, Pwn, OSINT.
- Target katalog: 15 challenge per kategori — 5 Easy, 5 Medium, 3 Hard, 2 Expert.
- Frontend React + TypeScript + Vite.
- Backend FastAPI + SQLAlchemy + SQLite.
- Flag disimpan di database hanya sebagai HMAC-SHA256 dengan `FLAG_PEPPER`.
- Challenge berbasis folder: `challenge.yml`, artefak publik, writeup, dan `verify.py`.
- Skor default: Easy 100, Medium 250, Hard 500, Expert 1000. Total 90 challenge = 31.500 poin.

Rancangan lengkap ada di [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Dokumentasi Web Exploitation ada di [docs/WEB_EXPLOITATION.md](docs/WEB_EXPLOITATION.md).

## Struktur proyek

```text
CTF-lab2027/
├── frontend/                # React + Vite + TypeScript + unit test + e2e Playwright
├── backend/
│   ├── app/                 # API, service, model, schema
│   ├── config/platform.yml  # kategori, difficulty, poin, batas
│   ├── migrations/          # Alembic
│   ├── tests/               # 29 tes backend + fixture WEB-900
│   └── pyproject.toml
├── challenges/
│   └── web/                 # 15 challenge Web Exploitation (Phase 3A)
├── infrastructure/          # disiapkan untuk Phase 4–5
├── scripts/
│   ├── migrate.py
│   ├── validate_challenges.py
│   ├── seed_db.py           # mendukung --category web
│   ├── lab_manager.py       # start/stop/status/logs/check lab Docker
│   ├── verify_challenges.py # verifier utama kategori Web
│   └── xss_bot.mjs          # admin bot terbatas untuk WEB-014
├── tests/                   # disiapkan untuk tes integrasi/keamanan lanjutan
├── docs/
│   ├── ARCHITECTURE.md
│   └── WEB_EXPLOITATION.md
├── .env.example
├── .gitignore
└── README.md
```

## Menjalankan secara lokal

Prasyarat: Python 3.12, Node.js 20.19+ (dites di Node 26), Git Bash atau terminal setara. Untuk challenge lab diperlukan Docker Engine/Desktop dengan Docker Compose. E2E dan WEB-014 memerlukan Google Chrome.

### 1. Backend

```bash
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -e "./backend[dev]"

cp .env.example .env
# Ganti SESSION_SECRET dan FLAG_PEPPER dengan nilai acak berbeda, misalnya:
# openssl rand -hex 32

.venv/Scripts/python scripts/migrate.py
.venv/Scripts/python scripts/seed_db.py --category web
.venv/Scripts/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

`seed_db.py --category web` hanya mem-validasi dan menonaktifkan challenge Web yang tidak ada di katalog Web, tanpa membutuhkan kategori lain. Seed bersifat idempoten: seed ulang tidak membuat duplikat dan tidak menghapus progres pengguna. Untuk fixture pengujian lama, gunakan `--challenges-root backend/tests/fixtures/challenges --allow-incomplete`; E2E saat ini memakai katalog Web asli (`WEB-002`).

### 2. Frontend

Di terminal lain:

```bash
cd frontend
npm install
npm run dev
```

Buka `http://127.0.0.1:5173`. Vite mem-proxy `/api` ke backend di `127.0.0.1:8000`.

### 3. Lab Docker Web Exploitation

Lab hanya bind ke loopback dan tidak memberikan akses internet, Docker socket, atau host filesystem ke container rentan. Panduan detail ada di [docs/WEB_EXPLOITATION.md](docs/WEB_EXPLOITATION.md).

```bash
# Mulai semua lab Web (atau ganti "all" dengan ID seperti WEB-006)
.venv/Scripts/python scripts/lab_manager.py start all

# Cek status, health, dan log
.venv/Scripts/python scripts/lab_manager.py status all
.venv/Scripts/python scripts/lab_manager.py check all
.venv/Scripts/python scripts/lab_manager.py logs WEB-014 --tail 100

# Hentikan semua lab
.venv/Scripts/python scripts/lab_manager.py stop all
```

## Verifier challenge

```bash
# Validasi katalog Web
.venv/Scripts/python scripts/validate_challenges.py --category web

# Pemeriksaan statis + verifier statis + lab yang sudah aktif
.venv/Scripts/python scripts/verify_challenges.py

# Pemeriksaan lengkap: jalankan lab yang belum aktif, verifikasi 15 challenge, lalu hentikan lab yang dijalankan
.venv/Scripts/python scripts/verify_challenges.py --with-labs
```

Verifier per challenge juga dapat dijalankan langsung, misalnya:

```bash
.venv/Scripts/python challenges/web/easy/web-002-header-trio/solution/verify.py
```

Untuk challenge lab, jalankan lab terkait terlebih dahulu. Verifier tidak mencetak flag di laporan utama dan mengembalikan exit code `0` hanya bila verifikasi berhasil.

## Pengujian

```bash
# Backend: 29 tes
cd backend
../.venv/Scripts/python -m pytest

# Frontend: typecheck, unit test, build
cd frontend
npm run typecheck
npm test
npm run build

# E2E Playwright (butuh backend + frontend menyala dan katalog Web sudah di-seed)
cd frontend
npm run test:e2e
```

Status pengujian Phase 3A:

- Backend: 29 tes lulus.
- Frontend: typecheck lulus, 5 unit test lulus, build produksi lulus.
- E2E Chrome headless: 3 skenario lulus (register, login, download, hint 1–2, submit salah/benar, review, dashboard, scoreboard, guest, mobile).
- Katalog Web: 15 challenge valid, distribusi 5/5/3/2.
- Verifier utama `--with-labs`: 15 PASS, 0 FAIL, 0 SKIP.
- Lab Docker: 10/10 target sehat; 260/260 pemeriksaan isolasi lulus (jaringan internal, loopback-only, tanpa internet, batas resource, non-root, read-only, tanpa Docker socket/host mount).

## Catatan keamanan

- Jangan commit `.env`, `data/`, atau file database.
- Jangan menaruh flag asli di source frontend, file publik, writeup, atau `verify.py`. Validator menolak flag literal di metadata, file publik, dan folder `solution/`.
- Default bind hanya `127.0.0.1`. Jangan membuka platform atau lab ke jaringan publik.
- Container rentan hanya berada di jaringan Docker internal tanpa internet; port loopback dilayani container proxy TCP tipis yang tidak memegang flag.
- Jangan me-mount Docker socket atau host filesystem ke container challenge.

## Langkah berikutnya

1. **Phase 3B–3F:** Cryptography, Digital Forensics, Reverse Engineering, Pwn, OSINT (15 challenge per kategori).
2. **Phase 4:** seed 90 challenge, integrasi penuh, ekspansi lab manager.
3. **Phase 5:** QA keamanan/fungsi, Docker Compose platform, dokumentasi final.
