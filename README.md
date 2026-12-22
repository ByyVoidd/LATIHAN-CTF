# LKS CTF Training Lab 2027

Platform latihan Capture The Flag lokal untuk persiapan LKS SMK bidang Cyber Security tingkat Kabupaten/Kota.

## Status proyek

- **Phase 1 — Architecture:** selesai dan disetujui.
- **Phase 2 — Core platform:** selesai dan teruji dengan satu challenge fixture.
- **Phase 3 — Challenge development:** belum dimulai. Katalog final 90 challenge belum dibuat.

Phase 2 mencakup backend FastAPI, database SQLite dengan migrasi Alembic, autentikasi lokal, API challenge, validasi flag, hint bertahap, file download, review setelah solved, dashboard, scoreboard, dan frontend React untuk seluruh alur inti.

## Rancangan

- 6 kategori: Web Exploitation, Digital Forensics, Cryptography, Reverse Engineering, Pwn, OSINT.
- Target katalog: 15 challenge per kategori — 5 Easy, 5 Medium, 3 Hard, 2 Expert.
- Frontend React + TypeScript + Vite.
- Backend FastAPI + SQLAlchemy + SQLite.
- Flag disimpan di database hanya sebagai HMAC-SHA256 dengan `FLAG_PEPPER`.
- Challenge berbasis folder: `challenge.yml`, artefak publik, writeup, dan `verify.py`.
- Skor default: Easy 100, Medium 250, Hard 500, Expert 1000. Total 90 challenge = 31.500 poin.

Rancangan lengkap ada di [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Struktur proyek

```text
CTF-lab2027/
├── frontend/                # React + Vite + TypeScript + tes unit + e2e Playwright
├── backend/
│   ├── app/                 # API, service, model, schema
│   ├── config/platform.yml  # kategori, difficulty, poin, batas
│   ├── migrations/          # Alembic
│   ├── tests/               # 25 tes backend + fixture WEB-900
│   └── pyproject.toml
├── challenges/              # 6 kategori; katalog final diisi pada Phase 3
├── infrastructure/          # disiapkan untuk Phase 4–5
├── scripts/
│   ├── migrate.py
│   ├── validate_challenges.py
│   └── seed_db.py
├── tests/                   # disiapkan untuk tes integrasi/keamanan lanjutan
├── docs/ARCHITECTURE.md
├── .env.example
├── .gitignore
└── README.md
```

## Menjalankan secara lokal

Prasyarat: Python 3.12, Node.js 20.19+ (dites di Node 26), Git Bash atau terminal setara.

### 1. Backend

```bash
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -e "./backend[dev]"

cp .env.example .env
# Ganti SESSION_SECRET dan FLAG_PEPPER dengan nilai acak berbeda, misalnya:
# openssl rand -hex 32

.venv/Scripts/python scripts/migrate.py
.venv/Scripts/python scripts/seed_db.py --challenges-root backend/tests/fixtures/challenges --allow-incomplete
.venv/Scripts/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

`--challenges-root backend/tests/fixtures/challenges --allow-incomplete` hanya untuk fase pengembangan ini. Seed katalog final nanti dijalankan dengan `scripts/seed_db.py` tanpa opsi tersebut; seed lengkap akan menonaktifkan fixture `WEB-900`.

### 2. Frontend

Di terminal lain:

```bash
cd frontend
npm install
npm run dev
```

Buka `http://127.0.0.1:5173`. Vite mem-proxy `/api` ke backend di `127.0.0.1:8000`.

Fixture demo `WEB-900` dapat diselesaikan dengan membaca `public/artifact.txt` lalu mendekode header `X-Lab-Clue` dari Base64. Verifier tersedia di `backend/tests/fixtures/challenges/web/easy/web-900-fixture/solution/verify.py`.

## Pengujian

```bash
# Backend
cd backend
../.venv/Scripts/python -m pytest

# Frontend: typecheck, unit test, build
cd frontend
npm run typecheck
npm test
npm run build

# E2E Playwright (butuh backend + frontend menyala dan fixture sudah di-seed)
cd frontend
npm run test:e2e
```

Status pengujian Phase 2:

- Backend: 25 tes lulus.
- Frontend: typecheck lulus, 5 unit test lulus, build produksi lulus.
- E2E Chrome headless: 3 skenario lulus (daftar → hint → submit salah → submit benar → review → dashboard → scoreboard, akses guest, tampilan mobile).

## Catatan keamanan

- Jangan commit `.env`, `data/`, atau file database.
- Jangan menaruh flag asli di source frontend, file publik, writeup, atau `verify.py`. Validator menolak flag literal di file publik dan folder `solution/`.
- Default bind hanya `127.0.0.1`. Jangan membuka platform atau lab ke jaringan publik.
- Layanan rentan untuk challenge hanya boleh berjalan di Docker terisolasi pada loopback; ini dikerjakan pada Phase 3–4.

## Langkah berikutnya

1. **Phase 3A — Web Exploitation:** 15 challenge, termasuk layanan lab terisolasi.
2. **Phase 3B–3F:** Cryptography, Digital Forensics, Reverse Engineering, Pwn, OSINT.
3. **Phase 4:** seed 90 challenge, integrasi penuh, lab manager.
4. **Phase 5:** QA keamanan/fungsi, Docker Compose, dokumentasi final.
