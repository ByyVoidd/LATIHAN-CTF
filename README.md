# LKS CTF Training Lab 2027

Platform latihan Capture The Flag lokal untuk persiapan LKS SMK bidang Cyber Security tingkat Kabupaten/Kota.

## Status proyek

- **Phase 1 — Architecture:** selesai.
- **Phase 2 — Core platform:** selesai dan teruji.
- **Phase 3A — Web Exploitation:** selesai — 15 challenge (5 Easy, 5 Medium, 3 Hard, 2 Expert), termasuk 10 lab Docker terisolasi, verifier otomatis, dokumentasi, dan pengujian.
- **Phase 3B — Digital Forensics:** selesai — 15 challenge statis berbasis artefak (5 Easy, 5 Medium, 3 Hard, 2 Expert), tanpa lab Docker, dengan metadata lengkap, hint bertahap, writeup, verifier otomatis, dokumentasi, dan pengujian.
- **Phase 3C — Cryptography:** selesai — 15 challenge statis (5 Easy, 5 Medium, 3 Hard, 2 Expert) mencakup cipher klasik, encoding, XOR, RSA, nonce reuse, hash, padding, signature, weak PRNG, dan rantai kriptografis, dengan metadata lengkap, hint bertahap, writeup, verifier otomatis, dokumentasi, dan pengujian.
- **Phase 3D — Reverse Engineering:** selesai — 15 challenge statis berbasis binary ELF64 x86-64 (5 Easy, 5 Medium, 3 Hard, 2 Expert) tanpa lab Docker, mencakup strings, perbandingan XOR, branch, transformasi byte, analisis simbol, rutin per-indeks, stack frame, FNV-1a dari sidik compiler, FSM, analisis dinamis, VM bytecode, Rust PIE teroptimasi, transformasi berlapis, interpreter register, dan rekonstruksi stateful, dengan metadata lengkap, hint bertahap, writeup, verifier otomatis, dokumentasi, dan pengujian.
- **Phase 3E — Pwn / Binary Exploitation:** selesai — 15 challenge offline berbasis 15 binary ELF64 x86-64 (5 Easy, 5 Medium, 3 Hard, 2 Expert) dan satu `lab_policy.txt`, mencakup stack overflow, off-by-one, integer confusion, format string, missing bounds check, ret2win, stack canary, NX/ROP, PIE leak, heap records/UAF, double free/tcache, gadget ROP, mitigasi gabungan, kebijakan isolasi lab, dan transformasi multi-tahap LCG, dengan metadata lengkap, tiga hint bertahap, writeup sembilan bagian, verifier otomatis, dokumentasi, dan pengujian.
- **Phase 3F — OSINT:** belum dimulai.

Phase 2 mencakup backend FastAPI, database SQLite dengan migrasi Alembic, autentikasi lokal, API challenge, validasi flag, hint bertahap, file download, review setelah solved, dashboard, scoreboard, dan frontend React untuk seluruh alur inti.

## Rancangan

- 6 kategori: Web Exploitation, Digital Forensics, Cryptography, Reverse Engineering, Pwn, OSINT.
- Target katalog: 15 challenge per kategori — 5 Easy, 5 Medium, 3 Hard, 2 Expert.
- Frontend React + TypeScript + Vite.
- Backend FastAPI + SQLAlchemy + SQLite.
- Flag disimpan di database hanya sebagai HMAC-SHA256 dengan `FLAG_PEPPER`.
- Challenge berbasis folder: `challenge.yml`, artefak publik, writeup, dan `verify.py`.
- Skor default: Easy 100, Medium 250, Hard 500, Expert 1000. Total 90 challenge = 31.500 poin.

Rancangan lengkap ada di [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Dokumentasi Web Exploitation ada di [docs/WEB_EXPLOITATION.md](docs/WEB_EXPLOITATION.md), dokumentasi Digital Forensics ada di [docs/DIGITAL_FORENSICS.md](docs/DIGITAL_FORENSICS.md), dokumentasi Cryptography ada di [docs/CRYPTOGRAPHY.md](docs/CRYPTOGRAPHY.md), dokumentasi Reverse Engineering ada di [docs/REVERSE_ENGINEERING.md](docs/REVERSE_ENGINEERING.md), dan dokumentasi Pwn ada di [docs/PWN.md](docs/PWN.md).

## Struktur proyek

```text
CTF-lab2027/
├── frontend/                # React + Vite + TypeScript + unit test + e2e Playwright
├── backend/
│   ├── app/                 # API, service, model, schema
│   ├── config/platform.yml  # kategori, difficulty, poin, batas
│   ├── migrations/          # Alembic
│   ├── tests/               # 58 tes backend + fixture WEB-900
│   └── pyproject.toml
├── challenges/
│   ├── web/                 # 15 challenge Web Exploitation (Phase 3A)
│   ├── forensics/           # 15 challenge Digital Forensics (Phase 3B)
│   ├── cryptography/        # 15 challenge Cryptography (Phase 3C)
│   ├── reverse-engineering/ # 15 challenge Reverse Engineering (Phase 3D)
│   └── pwn/                 # 15 challenge Pwn / Binary Exploitation (Phase 3E)
├── infrastructure/          # disiapkan untuk Phase 4–5
├── scripts/
│   ├── migrate.py
│   ├── validate_challenges.py
│   ├── seed_db.py           # mendukung --category web / forensics / cryptography / reverse / pwn
│   ├── lab_manager.py       # start/stop/status/logs/check lab Docker
│   ├── start-backend.ps1    # jalankan backend lokal (Windows)
│   ├── start-frontend.ps1   # jalankan frontend Vite lokal (Windows)
│   ├── start-platform.ps1   # jalankan backend + frontend + health check
│   ├── stop-platform.ps1    # hentikan proses platform milik proyek
│   ├── health-check.ps1     # wrapper health check lokal
│   ├── health_check.py      # health check live + deep smoke test
│   ├── verify_challenges.py # verifier utama per kategori (default: web)
│   └── xss_bot.mjs          # admin bot terbatas untuk WEB-014
├── tests/                   # disiapkan untuk tes integrasi/keamanan lanjutan
├── docs/
│   ├── ARCHITECTURE.md
│   ├── WEB_EXPLOITATION.md
│   ├── DIGITAL_FORENSICS.md
│   ├── CRYPTOGRAPHY.md
│   ├── REVERSE_ENGINEERING.md
│   ├── PWN.md
│   └── LOCAL_DEVELOPMENT.md
├── .env.example
├── .gitignore
└── README.md
```

## Menjalankan secara lokal

Prasyarat: Python 3.12, Node.js 20.19+ (dites di Node 26), Git Bash atau terminal setara. Untuk challenge lab diperlukan Docker Engine/Desktop dengan Docker Compose. E2E dan WEB-014 memerlukan Google Chrome.

Untuk Windows, gunakan script lokal berikut dan panduan lengkap di [docs/LOCAL_DEVELOPMENT.md](docs/LOCAL_DEVELOPMENT.md):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-platform.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\health-check.ps1
powershell -ExecutionPolicy Bypass -File .\scripts\stop-platform.ps1
```

Script memeriksa dependency, port, konfigurasi `.env`, database, dan kesehatan platform; tidak mencetak secret dan tidak menghapus database. Perintah manual di bawah tetap berlaku.

### 1. Backend

```bash
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -e "./backend[dev]"

cp .env.example .env
# Ganti SESSION_SECRET dan FLAG_PEPPER dengan nilai acak berbeda, misalnya:
# openssl rand -hex 32

.venv/Scripts/python scripts/migrate.py
.venv/Scripts/python scripts/seed_db.py --category web
.venv/Scripts/python scripts/seed_db.py --category forensics
.venv/Scripts/python scripts/seed_db.py --category cryptography
.venv/Scripts/python scripts/seed_db.py --category reverse
.venv/Scripts/python scripts/seed_db.py --category pwn
.venv/Scripts/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8001
```

`seed_db.py --category <kategori>` hanya mem-validasi dan menonaktifkan challenge pada kategori yang dipilih, tanpa membutuhkan kategori lain. Alias `--category reverse` di-resolve ke key platform `reverse-engineering`; kategori Pwn memakai key `pwn`. Seed bersifat idempoten: seed ulang tidak membuat duplikat dan tidak menghapus progres pengguna, termasuk saat seed `--category forensics`, `--category cryptography`, `--category reverse`, atau `--category pwn` dijalankan setelah kategori lain ter-seed. Untuk fixture pengujian lama, gunakan `--challenges-root backend/tests/fixtures/challenges --allow-incomplete`; E2E saat ini memakai katalog Web asli (`WEB-002`). Challenge Digital Forensics, Cryptography, Reverse Engineering, dan Pwn tidak memerlukan Docker dan dapat diunduh langsung dari halaman challenge.

### 2. Frontend

Di terminal lain:

```bash
cd frontend
npm install
npm run dev
```

Buka `http://localhost:5173`. Vite mem-proxy `/api` ke backend di `127.0.0.1:8001`. Gunakan konsisten `http://localhost:5173` di browser agar origin sesuai `FRONTEND_ORIGIN`.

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

# Validasi katalog Digital Forensics
.venv/Scripts/python scripts/validate_challenges.py --category forensics

# Validasi katalog Cryptography
.venv/Scripts/python scripts/validate_challenges.py --category cryptography

# Validasi katalog Reverse Engineering (alias reverse -> reverse-engineering)
.venv/Scripts/python scripts/validate_challenges.py --category reverse

# Validasi katalog Pwn
.venv/Scripts/python scripts/validate_challenges.py --category pwn

# Pemeriksaan statis + verifier Web + lab yang sudah aktif
.venv/Scripts/python scripts/verify_challenges.py

# Pemeriksaan lengkap Web: jalankan lab yang belum aktif, verifikasi 15 challenge, lalu hentikan lab yang dijalankan
.venv/Scripts/python scripts/verify_challenges.py --with-labs

# Pemeriksaan lengkap Digital Forensics (15 challenge statis tanpa Docker)
.venv/Scripts/python scripts/verify_challenges.py --category forensics

# Pemeriksaan lengkap Cryptography (15 challenge statis tanpa Docker)
.venv/Scripts/python scripts/verify_challenges.py --category cryptography

# Pemeriksaan lengkap Reverse Engineering (15 challenge statis tanpa Docker)
.venv/Scripts/python scripts/verify_challenges.py --category reverse

# Pemeriksaan lengkap Pwn (15 challenge offline dengan ELF64 x86-64, tanpa Docker)
.venv/Scripts/python scripts/verify_challenges.py --category pwn
```

Verifier per challenge juga dapat dijalankan langsung, misalnya:

```bash
.venv/Scripts/python challenges/web/easy/web-002-header-trio/solution/verify.py
.venv/Scripts/python challenges/forensics/easy/for-001-double-identity/solution/verify.py
.venv/Scripts/python challenges/cryptography/easy/cry-001-alphabet-in-disguise/solution/verify.py
.venv/Scripts/python challenges/reverse-engineering/easy/rev-001-strings-dont-lie/solution/verify.py
.venv/Scripts/python challenges/pwn/easy/pwn-001-the-unsafe-input/solution/verify.py
```

Untuk challenge lab, jalankan lab terkait terlebih dahulu. Untuk binary Pwn yang sengaja rentan, jangan jalankan di host; analisis statis dan verifier tidak memerlukan eksekusi binary. Verifier tidak mencetak flag di laporan utama dan mengembalikan exit code `0` hanya bila verifikasi berhasil.

## Pengujian

```bash
# Backend: 58 tes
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

- Backend: 29 tes lulus pada saat penyelesaian Phase 3A (total saat ini 58 tes termasuk Phase 3B, 3C, 3D, dan 3E).
- Frontend: typecheck lulus, 5 unit test lulus, build produksi lulus.
- E2E Chrome headless: 3 skenario lulus (register, login, download, hint 1–2, submit salah/benar, review, dashboard, scoreboard, guest, mobile).
- Katalog Web: 15 challenge valid, distribusi 5/5/3/2.
- Verifier utama `--with-labs`: 15 PASS, 0 FAIL, 0 SKIP.
- Lab Docker: 10/10 target sehat; 260/260 pemeriksaan isolasi lulus (jaringan internal, loopback-only, tanpa internet, batas resource, non-root, read-only, tanpa Docker socket/host mount).

Status pengujian Phase 3B:

- Katalog Digital Forensics: 15 challenge valid, distribusi 5/5/3/2, total 5.250 poin, 42 artefak publik, 45 hint.
- `verify_challenges.py --category forensics`: 10 PASS pemeriksaan statis, 15 PASS verifier, 0 FAIL, 0 SKIP.
- Seed `--category forensics` dua kali: seed pertama membuat 15 challenge, seed ulang idempoten; challenge Web, 2 user, dan 2 solve lama tetap utuh.
- Backend: 35 tes lulus pada saat penyelesaian Phase 3B (29 tes lama + 6 tes Phase 3B).
- Frontend: typecheck lulus, 5 unit test lulus, build produksi lulus.
- Regresi Web: `validate_challenges.py --category web` dan `verify_challenges.py` default tetap lulus (5 verifier statis PASS, 10 lab SKIP tanpa `--with-labs`).

Status pengujian Phase 3C:

- Katalog Cryptography: 15 challenge valid, distribusi 5/5/3/2, total 5.250 poin, 21 artefak publik, 45 hint.
- `verify_challenges.py --category cryptography`: 10 PASS pemeriksaan statis, 15 PASS verifier, 0 FAIL, 0 SKIP, Docker lab 0/0.
- Seluruh 15 verifier juga diuji menolak artefak yang diubah dan tidak mencetak flag pada kondisi tersebut.
- Seed `--category cryptography` dua kali: seed pertama membuat 15 challenge, seed ulang memperbarui 15 challenge tanpa duplikat; data Web, Forensics, pengguna, dan solve lama tetap utuh.
- Backend: 42 tes lulus (35 tes lama + 7 tes Phase 3C).
- Frontend: typecheck lulus, 5 unit test lulus, build produksi lulus.
- Regresi Web: 5 verifier statis PASS, 10 lab SKIP tanpa `--with-labs`; regresi Forensics: 15 PASS, 0 FAIL, 0 SKIP.

Status pengujian Phase 3D:

- Katalog Reverse Engineering: 15 challenge valid, distribusi 5/5/3/2, total 5.250 poin, 16 artefak publik (15 ELF64 x86-64 + `run_note.txt`), 45 hint.
- `validate_challenges.py --category reverse`: 15 challenge valid; alias `reverse` di-resolve ke `reverse-engineering` tanpa mengubah key platform.
- `verify_challenges.py --category reverse`: 10 PASS pemeriksaan statis, 15 PASS verifier, 0 FAIL, 0 SKIP, Docker lab 0/0.
- Seluruh 15 verifier juga diuji menolak artefak yang diubah dan tidak mencetak flag pada kondisi tersebut.
- Seed `--category reverse` dua kali pada database demo: seed pertama membuat 15 challenge/45 hint/16 file, seed ulang memperbarui 15 challenge tanpa duplikat; total 61 challenge, 2 user, 2 solve, 4 attempt, dan 4 hint unlock lama tetap utuh.
- Backend: 50 tes lulus (42 tes lama + 8 tes Phase 3D).
- Frontend: typecheck lulus, 5 unit test lulus, build produksi lulus.
- Regresi Web: 5 verifier statis PASS, 10 lab SKIP tanpa `--with-labs`; regresi Forensics dan Cryptography: masing-masing 15 PASS, 0 FAIL, 0 SKIP.

Status pengujian Phase 3E:

- Katalog Pwn: 15 challenge valid, distribusi 5/5/3/2, total 5.250 poin, 16 artefak publik (15 ELF64 x86-64 + `lab_policy.txt`), 45 hint.
- `validate_challenges.py --category pwn`: 15 challenge valid; kategori `pwn` memakai prefix `PWN` order 5 tanpa mengubah alias `reverse`.
- `verify_challenges.py --category pwn`: 10 PASS pemeriksaan statis, 15 PASS verifier, 0 FAIL, 0 SKIP, Docker lab 0/0.
- Seluruh 15 verifier diuji menolak blob dengan checksum rusak dan artefak publik yang diubah, tanpa mencetak flag pada kondisi gagal.
- Seed `--category pwn` dua kali pada database demo: seed pertama membuat 15 challenge/45 hint/16 file, seed ulang memperbarui 15 challenge tanpa duplikat; total 76 challenge, challenge kategori lain beserta pengguna, solve, attempt, dan hint unlock lama tetap utuh.
- Backend: 58 tes lulus (50 tes lama + 8 tes Phase 3E).
- Frontend: typecheck lulus, 5 unit test lulus, build produksi lulus.
- Regresi Web, Forensics, Cryptography, dan Reverse Engineering dijalankan ulang tanpa kegagalan.
- Docker: seluruh challenge Pwn bertipe `lab.type: none` sehingga tidak ada layanan lab yang perlu dijalankan. Docker daemon tidak tersedia pada lingkungan validasi; tidak ada klaim pengujian isolasi container aktual untuk Phase 3E.

## Catatan keamanan

- Jangan commit `.env`, `data/`, atau file database.
- Jangan menaruh flag asli di source frontend, file publik, writeup, atau `verify.py`. Validator menolak flag literal di metadata, file publik, dan folder `solution/`.
- Default bind hanya `127.0.0.1`. Jangan membuka platform atau lab ke jaringan publik.
- Container rentan hanya berada di jaringan Docker internal tanpa internet; port loopback dilayani container proxy TCP tipis yang tidak memegang flag.
- Jangan me-mount Docker socket atau host filesystem ke container challenge.
- Binary Pwn sengaja rentan; jangan menjalankannya di host atau jaringan nyata. Gunakan hanya sandbox Linux terisolasi tanpa jaringan. Verifier Pwn berjalan statis dan tidak mengeksekusi binary.

## Langkah berikutnya

1. **Phase 3F:** OSINT (15 challenge).
2. **Phase 4:** seed 90 challenge, integrasi penuh, ekspansi lab manager.
3. **Phase 5:** QA keamanan/fungsi, Docker Compose platform, dokumentasi final.
