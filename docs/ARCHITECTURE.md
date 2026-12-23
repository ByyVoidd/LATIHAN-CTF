# Arsitektur LKS CTF Training Lab 2027

Dokumen ini adalah hasil **Phase 1 — Architecture**. Isinya menjelaskan kebutuhan, pilihan teknologi, struktur proyek, model data, kontrak API, format challenge, model keamanan, dan rencana implementasi.

Status: **disetujui**. Phase 1 selesai, Phase 2 (core platform) sudah diimplementasikan, Phase 3A (Web Exploitation, 15 challenge), Phase 3B (Digital Forensics, 15 challenge), Phase 3C (Cryptography, 15 challenge), Phase 3D (Reverse Engineering, 15 challenge), dan Phase 3E (Pwn / Binary Exploitation, 15 challenge) selesai dan teruji. Kategori Phase 3F dan katalog 90 challenge final dikerjakan pada tahap Phase 3 berikutnya.

---

## 1. Tujuan dan batasan

Platform harus:

- Menyediakan 6 kategori dengan minimal 15 challenge per kategori.
- Memiliki distribusi 5 Easy, 5 Medium, 3 Hard, dan 2 Expert per kategori.
- Menyimpan flag di sisi server dan memvalidasi setiap jawaban di backend.
- Menyediakan dashboard, browser challenge, hint bertahap, file download, pembahasan setelah solved, progres, dan scoreboard lokal.
- Menjadi lingkungan latihan CTF yang nyata: setiap challenge punya artefak, skenario, dan mekanisme penyelesaian yang dapat diuji.
- Mudah diperluas: challenge baru cukup ditambahkan sebagai folder, lalu divalidasi dan di-seed.
- Tidak mengekspos layanan rentan ke jaringan publik.
- Tidak memberikan akses challenge ke filesystem host.

Asumsi operasi:

- Platform berjalan lokal di satu mesin peserta atau instruktur.
- Default bind adalah `127.0.0.1`.
- Bahasa antarmuka adalah Indonesia, dengan istilah teknis Inggris bila diperlukan.
- Scoreboard memakai akun lokal pada database yang sama. Tidak ada layanan eksternal wajib.

---

## 2. Pilihan teknologi

| Bagian | Teknologi | Alasan |
|---|---|---|
| Frontend | React, TypeScript, Vite, React Router, CSS variables | Ringan, modular, tidak bergantung pada UI kit berat. |
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy 2, Alembic, Uvicorn | Kontrak API jelas, validasi kuat, mudah diuji. Python juga sesuai untuk tooling challenge. |
| Database | SQLite mode WAL | Tidak perlu server terpisah, cukup untuk lab lokal, dan tetap mudah dipindah ke PostgreSQL lewat SQLAlchemy. |
| Autentikasi | Akun lokal, sesi cookie HttpOnly, Argon2id untuk password | Tidak membutuhkan penyedia identitas eksternal. |
| Flag storage | HMAC-SHA256 dengan `FLAG_PEPPER` | Flag asli tidak disimpan di database, log, atau frontend. |
| Challenge format | Folder + `challenge.yml` + aset + writeup + verifier | Satu challenge adalah satu unit yang mandiri dan mudah ditinjau. |
| Tooling challenge | Python + library standar, Pillow, dnfile/pyelftools bila diperlukan, gcc untuk binary | Sebagian besar artefak dapat dibuat ulang secara deterministik. |
| Lab isolation | Docker dan Docker Compose dengan profil lab | Batas resource, jaringan, dan filesystem dapat diatur per layanan. |
| Pengujian | pytest, httpx, Vitest, Playwright untuk alur utama | Menguji API, keamanan, frontend, dan alur peserta. |
| Deployment lokal | Docker Compose untuk platform + profil terpisah untuk lab | Menjaga platform dan layanan rentan tetap terpisah. |

Catatan versi: versi dependency akan dikunci di lockfile saat Phase 2. Backend resmi berjalan di Python 3.12 melalui virtual environment atau container, bukan Python global mesin.

---

## 3. Struktur direktori proyek

Root proyek adalah folder `CTF-lab2027/` saat ini.

```text
CTF-lab2027/
├── frontend/
│   ├── src/
│   │   ├── api/              # client API, tipe response
│   │   ├── components/       # komponen bersama
│   │   ├── features/         # auth, challenges, dashboard, scoreboard
│   │   ├── pages/
│   │   ├── styles/
│   │   └── types/
│   ├── public/
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── api/              # router per domain
│   │   ├── core/             # config, security, rate limit
│   │   ├── db/               # engine, session, base
│   │   ├── models/           # tabel SQLAlchemy
│   │   ├── schemas/          # model Pydantic
│   │   ├── repositories/     # query database
│   │   └── services/         # challenge, flag, scoring, progress, files
│   ├── config/
│   │   └── platform.yml      # kategori, difficulty, poin, batas
│   ├── migrations/           # Alembic
│   ├── tests/
│   └── pyproject.toml
├── challenges/
│   ├── web/
│   │   ├── easy/
│   │   │   └── web-001-http-header/
│   │   │       ├── challenge.yml
│   │   │       ├── public/           # hanya file yang boleh diunduh peserta
│   │   │       ├── solution/
│   │   │       │   ├── WRITEUP.md
│   │   │       │   └── verify.py
│   │   │       └── lab/              # opsional, untuk layanan rentan
│   │   ├── medium/
│   │   ├── hard/
│   │   └── expert/
│   ├── forensics/
│   ├── cryptography/
│   ├── reverse-engineering/
│   ├── pwn/
│   └── osint/
├── infrastructure/
│   ├── docker/               # Dockerfile platform
│   ├── nginx/                # konfigurasi produksi lokal
│   ├── labs/                 # template dan status lab
│   └── compose.platform.yml
├── scripts/
│   ├── migrate.py
│   ├── validate_challenges.py
│   ├── seed_db.py
│   ├── verify_challenges.py
│   ├── lab_manager.py
│   └── xss_bot.mjs
├── tests/
│   ├── integration/
│   ├── security/
│   └── e2e/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── WEB_EXPLOITATION.md
│   ├── DIGITAL_FORENSICS.md
│   ├── CRYPTOGRAPHY.md
│   ├── REVERSE_ENGINEERING.md
│   ├── PWN.md
│   ├── CHALLENGE_AUTHORING.md
│   ├── SECURITY.md
│   └── TESTING.md
├── .env.example
├── .gitignore
└── README.md
```

Path challenge selalu mengikuti pola:

```text
challenges/<category>/<difficulty>/<slug>/
```

`category`, `difficulty`, ID, dan slug harus cocok dengan isi `challenge.yml`. Validator menolak ketidakcocokan.

---

## 4. Komponen dan aliran data

### 4.1 Frontend

Frontend hanya berkomunikasi dengan `/api` dan tidak pernah menerima:

- flag asli,
- hash flag,
- `FLAG_PEPPER`, `SESSION_SECRET`, atau isi `.env`,
- path filesystem internal,
- writeup sebelum challenge diselesaikan.

Halaman utama:

- **Dashboard** — total challenge, solved, unsolved, poin, progres per kategori, aktivitas terbaru.
- **Challenge browser** — filter kategori, difficulty, status, pencarian, dan pagination.
- **Challenge detail** — deskripsi, skenario, tujuan, topik, tools, file, hint bertahap, form submit flag.
- **Review** — pembahasan dan learning objectives, hanya muncul setelah solved.
- **Scoreboard** — ranking lokal, total skor, jumlah solved, performa per kategori.
- **Auth** — daftar akun lokal, login, logout.

### 4.2 Backend

Backend adalah satu-satunya sumber kebenaran untuk:

- status solved,
- poin,
- ranking,
- isi hint yang sudah dibuka,
- akses file,
- akses writeup,
- validasi flag.

Modul backend dipisah berdasarkan tanggung jawab:

| Modul | Tanggung jawab |
|---|---|
| `challenge_service` | Membaca katalog challenge untuk API dalam bentuk yang sudah disaring. |
| `flag_validator` | Normalisasi input, HMAC, perbandingan constant-time, rate limit, pencatatan attempt. |
| `scoring_service` | Menentukan poin dari konfigurasi, mencegah poin ganda, menghitung ranking. |
| `progress_service` | Ringkasan dashboard, progres kategori, aktivitas. |
| `file_service` | Otorisasi file berdasarkan challenge, validasi path, pengiriman aman. |
| `hint_service` | Membuka hint secara berurutan dan idempoten. |
| `review_service` | Memberikan writeup hanya kepada user yang sudah solved. |
| `challenge_loader` | Validasi YAML, aset, dan data sebelum seed ke database. |

### 4.3 Alur validasi flag

1. Peserta mengirim `flag` ke endpoint submit. Backend membutuhkan sesi yang valid.
2. Backend memeriksa rate limit per user.
3. Jika challenge sudah solved oleh user, backend mengembalikan `already_solved` tanpa memeriksa flag dan tanpa menambah poin.
4. Backend memotong spasi di awal dan akhir input. Perbandingan dilakukan case-sensitive, tanpa normalisasi lain.
5. Backend menghitung `HMAC-SHA256(FLAG_PEPPER, flag)` lalu membandingkannya dengan `challenges.flag_hmac` memakai perbandingan constant-time.
6. Jika salah, backend mencatat attempt tanpa menyimpan flag dan mengembalikan `incorrect`.
7. Jika benar, backend dalam satu transaksi:
   - menyisipkan baris `solves` dengan primary key `(user_id, challenge_id)`,
   - menyimpan poin yang diberikan,
   - mencatat aktivitas `solved`.
8. Respons hanya berisi status, poin yang diperoleh, dan skor total baru. Flag tidak pernah dipantulkan kembali.

### 4.4 Pipeline challenge

```text
challenge.yml + public/ + solution/
        │
        ▼
validate_challenges.py  ── schema, distribusi, ID unik, flag unik, path aman
        │
        ▼
verify_challenges.py    ── menjalankan verifier, memastikan flag dapat diperoleh
        │
        ▼
seed_db.py              ── upsert metadata, hash flag, daftar file, hint
        │
        ▼
Database + API          ── frontend hanya melihat metadata yang diizinkan
```

`seed_db.py` bersifat idempoten. Seed ulang memperbarui metadata challenge tanpa menghapus `solves`, `attempts`, `hint_unlocks`, atau akun pengguna. Perubahan ID challenge harus dihindari setelah dipakai.

Seed parsial kategori didukung dengan `seed_db.py --category <kategori>` (dan `validate_challenges.py --category <kategori>`), misalnya `web`, `forensics`, `cryptography`, `reverse`, atau `pwn`. Alias `reverse` di-resolve ke key platform `reverse-engineering`; folder challenge tetap memakai nama key tersebut. Validasi distribusi dan penonaktifan challenge yang hilang dibatasi ke kategori yang dipilih, sehingga kategori yang belum dibuat tidak diperlukan dan challenge kategori lain tidak tersentuh. ID challenge Web yang hilang dari katalog Web (misalnya fixture `WEB-900`) akan dinonaktifkan; dengan cara yang sama, seed ulang Forensics, Cryptography, Reverse Engineering, atau Pwn hanya memperbarui kategorinya dan mempertahankan progres peserta.

---

## 5. Model data

Database memakai tabel relasional. Array kecil seperti daftar topik dan tools disimpan sebagai JSON yang tervalidasi.

### 5.1 `users`

| Kolom | Keterangan |
|---|---|
| `id` | Integer primary key. |
| `username` | Unik, 3–32 karakter, disimpan lowercase. |
| `display_name` | Nama tampilan, default sama dengan username. |
| `password_hash` | Argon2id. |
| `created_at` | Waktu pembuatan. |

Tidak ada role admin di aplikasi web. Pengelolaan katalog dilakukan lewat CLI/script, bukan panel admin yang menambah permukaan serangan.

### 5.2 `sessions`

| Kolom | Keterangan |
|---|---|
| `token_hash` | Primary key, HMAC-SHA256 dari token acak dengan `SESSION_SECRET`. Token asli hanya ada di cookie. |
| `user_id` | FK ke `users`. |
| `created_at` | Waktu dibuat. |
| `expires_at` | Waktu kedaluwarsa. |
| `revoked_at` | Nullable; diisi saat logout. |

### 5.3 `challenges`

| Kolom | Keterangan |
|---|---|
| `id` | Primary key, misalnya `WEB-001`. |
| `slug` | Unik, huruf kecil dan tanda hubung. |
| `name` | Nama challenge. |
| `category` | Salah satu dari 6 kategori di `platform.yml`. |
| `difficulty` | `easy`, `medium`, `hard`, atau `expert`. |
| `points` | Harus sama dengan poin difficulty di konfigurasi. |
| `description` | Markdown teks. |
| `scenario` | Markdown teks. |
| `objectives` | JSON array string. |
| `topics` | JSON array string. |
| `tools` | JSON array string. |
| `learning_objectives` | JSON array string. |
| `tags` | JSON array string. |
| `flag_hmac` | HMAC-SHA256 flag, hex. |
| `flag_format_version` | Versi skema hashing, default `1`. |
| `writeup_md` | Isi pembahasan dari `solution/WRITEUP.md`. |
| `lab_json` | Nullable; metadata lab tanpa secret. |
| `author` | Nama pembuat. |
| `version` | Versi challenge. |
| `is_active` | Boolean; challenge nonaktif tidak tampil ke peserta. |
| `created_at`, `updated_at` | Waktu. |

Flag asli, `FLAG_PEPPER`, dan path filesystem internal tidak ada di tabel ini.

### 5.4 `challenge_hints`

| Kolom | Keterangan |
|---|---|
| `id` | Primary key. |
| `challenge_id` | FK ke `challenges`. |
| `sequence` | Urutan 1..n; unik per challenge. |
| `text` | Isi hint. |
| `created_at` | Waktu. |

Hint dibuka berurutan. Hint gratis, tanpa pengurangan poin.

### 5.5 `challenge_files`

| Kolom | Keterangan |
|---|---|
| `id` | Primary key. |
| `challenge_id` | FK ke `challenges`. |
| `display_name` | Nama file yang dilihat peserta. |
| `storage_path` | Path relatif di bawah folder challenge, misalnya `public/capture.pcap`. |
| `content_type` | Tipe MIME. |
| `size_bytes` | Ukuran file. |
| `sha256` | Checksum untuk verifikasi integritas saat seed. |

Hanya file yang terdaftar di tabel ini yang dapat diunduh. Path absolut, `..`, symlink, dan file di luar `public/` ditolak.

### 5.6 `solves`

| Kolom | Keterangan |
|---|---|
| `user_id` | FK ke `users`; bagian dari primary key komposit. |
| `challenge_id` | FK ke `challenges`; bagian dari primary key komposit. |
| `points_awarded` | Poin yang diberikan saat solve pertama. |
| `solved_at` | Waktu solve. |

Primary key komposit mencegah poin ganda dan duplicate solve.

### 5.7 `attempts`

| Kolom | Keterangan |
|---|---|
| `id` | Primary key. |
| `user_id` | FK ke `users`. |
| `challenge_id` | FK ke `challenges`. |
| `is_correct` | Boolean. |
| `created_at` | Waktu percobaan. |

Tidak ada kolom flag mentah atau hash flag yang dikirim peserta. Attempt dipakai untuk rate limit dan audit. Attempt lama dapat dibersihkan otomatis.

### 5.8 `hint_unlocks`

| Kolom | Keterangan |
|---|---|
| `user_id`, `hint_id` | Primary key komposit. |
| `unlocked_at` | Waktu hint dibuka. |

### 5.9 `activity`

| Kolom | Keterangan |
|---|---|
| `id` | Primary key. |
| `user_id` | FK ke `users`. |
| `type` | `solved` atau `hint_unlocked`. |
| `challenge_id` | FK ke `challenges`. |
| `metadata_json` | Data tambahan, misalnya poin atau nomor hint. |
| `created_at` | Waktu. |

### 5.10 Aturan turunan

- Total skor user = jumlah `points_awarded` pada `solves`.
- Progres kategori = jumlah solve kategori tersebut dibagi total challenge aktif kategori tersebut.
- Ranking diurutkan berdasarkan total skor tertinggi, lalu waktu solve terakhir paling awal, lalu username.
- Endpoint scoreboard hanya membaca data lokal dan tidak menerima input skor dari client.

---

## 6. Kontrak API

Semua endpoint berada di bawah `/api`. Format error seragam:

```json
{
  "error": {
    "code": "INVALID_FLAG",
    "message": "Format flag tidak valid."
  }
}
```

Cookie sesi: `lks_session`, `HttpOnly`, `SameSite=Lax`, `Path=/`, dan `Secure` saat HTTPS. Semua request yang mengubah data wajib lolos pemeriksaan `Origin` terhadap `FRONTEND_ORIGIN` sebagai pertahanan tambahan CSRF.

### 6.1 Autentikasi

| Method | Path | Akses | Fungsi |
|---|---|---|---|
| `POST` | `/api/auth/register` | Publik bila `ALLOW_REGISTRATION=true` | Membuat akun lokal, langsung membuat sesi. |
| `POST` | `/api/auth/login` | Publik | Login dan membuat sesi. |
| `POST` | `/api/auth/logout` | Sesi | Mencabut sesi. |
| `GET` | `/api/auth/me` | Publik | Mengembalikan user aktif atau `null`. |

### 6.2 Katalog dan meta

| Method | Path | Akses | Fungsi |
|---|---|---|---|
| `GET` | `/api/meta` | Publik | Kategori, difficulty, poin, batas submit, dan status registrasi. |
| `GET` | `/api/challenges` | Publik | Daftar challenge tersanitasi. Query: `category`, `difficulty`, `status` (`solved`/`unsolved`), `q`, `page`, `limit`, `sort`. |
| `GET` | `/api/challenges/{id}` | Publik | Detail challenge, hint yang sudah dibuka, jumlah file, status solved. Tidak berisi flag, writeup, atau hint yang belum dibuka. |
| `GET` | `/api/challenges/{id}/files/{file_id}` | Publik | Mengunduh file terdaftar sebagai attachment. |
| `POST` | `/api/challenges/{id}/hints/{hint_id}/unlock` | Sesi | Membuka hint berikutnya. Idempoten untuk hint yang sudah terbuka; menolak lompatan urutan. |
| `POST` | `/api/challenges/{id}/submit` | Sesi | Body `{ "flag": "LKS{...}" }`. Mengembalikan `correct`, `incorrect`, atau `already_solved`. |
| `GET` | `/api/challenges/{id}/review` | Sesi + solved | Mengembalikan writeup, expected solution, dan learning objectives. `403` bila belum solved. |

### 6.3 Progres dan scoreboard

| Method | Path | Akses | Fungsi |
|---|---|---|---|
| `GET` | `/api/dashboard` | Sesi | Total challenge, solved, unsolved, poin, progres per kategori, aktivitas terbaru. |
| `GET` | `/api/activity` | Sesi | Aktivitas user dengan pagination. |
| `GET` | `/api/scoreboard` | Publik | Ranking lokal, total skor, solved, performa per kategori, dan posisi user aktif. |

### 6.4 Contoh respons submit

Benar, solve pertama:

```json
{
  "status": "correct",
  "points_awarded": 100,
  "total_score": 350,
  "solved_count": 3,
  "challenge_id": "WEB-001"
}
```

Sudah pernah solved:

```json
{
  "status": "already_solved",
  "points_awarded": 0,
  "total_score": 350,
  "challenge_id": "WEB-001"
}
```

Salah:

```json
{
  "status": "incorrect",
  "points_awarded": 0,
  "challenge_id": "WEB-001"
}
```

Aturan tambahan:

- Submit tanpa sesi: `401`.
- Challenge tidak dikenal atau nonaktif: `404`.
- Flag melebihi 200 karakter atau kosong: `422`.
- Terlalu banyak submit: `429` dengan header `Retry-After`.
- Respons submit tidak pernah memuat flag, hash, atau petunjuk karakter flag.
- Endpoint review mengembalikan `403` sebelum solved, bukan `404`, agar status dapat ditampilkan dengan jelas.

---

## 7. Konfigurasi terpusat

`backend/config/platform.yml` menjadi satu-satunya sumber untuk:

```yaml
categories:
  - key: web
    label: Web Exploitation
    order: 1
  - key: forensics
    label: Digital Forensics
    order: 2
  - key: cryptography
    label: Cryptography
    order: 3
  - key: reverse-engineering
    label: Reverse Engineering
    order: 4
  - key: pwn
    label: Pwn
    order: 5
  - key: osint
    label: OSINT
    order: 6

difficulties:
  easy:
    label: Easy
    points: 100
    per_category: 5
  medium:
    label: Medium
    points: 250
    per_category: 5
  hard:
    label: Hard
    points: 500
    per_category: 3
  expert:
    label: Expert
    points: 1000
    per_category: 2

limits:
  flag_max_length: 200
  username_min_length: 3
  username_max_length: 32
  password_min_length: 10
  page_size_default: 12
  page_size_max: 50
```

Validator challenge membaca file ini. Backend dan frontend membaca nilai yang sama lewat `/api/meta`, sehingga tidak ada daftar kategori atau poin yang di-hardcode di frontend.

Skor maksimum untuk 90 challenge:

| Difficulty | Jumlah/kategori | Poin | Subtotal/kategori |
|---|---:|---:|---:|
| Easy | 5 | 100 | 500 |
| Medium | 5 | 250 | 1.250 |
| Hard | 3 | 500 | 1.500 |
| Expert | 2 | 1000 | 2.000 |
| **Total** | **15** |  | **5.250** |

Total seluruh kategori: **31.500 poin**.

Hint tidak mengurangi poin. Jawaban salah tidak mengurangi poin. Solve pertama memberikan poin penuh. Solve berikutnya untuk challenge yang sama memberikan 0 poin.

---

## 8. Format challenge dan quality gate

Setiap challenge wajib memiliki file berikut:

```text
challenges/<category>/<difficulty>/<slug>/
├── challenge.yml
├── public/                 # minimal satu file bila challenge menyediakan artefak
├── solution/
│   ├── WRITEUP.md
│   └── verify.py
└── lab/                    # wajib untuk challenge bertipe service
```

Contoh `challenge.yml`:

```yaml
id: WEB-001
name: "Contoh Nama Challenge"
slug: web-001-contoh
category: web
difficulty: easy
author: "Tim Lab"
version: 1
points: 100

description: |
  Deskripsi singkat yang tidak membocorkan jawaban.

scenario: |
  Situasi nyata yang dihadapi peserta.

objectives:
  - Tujuan yang harus dicapai.

topics:
  - HTTP headers
tools:
  - curl
learning_objectives:
  - Memahami cara membaca header HTTP.
tags:
  - http
  - header

hints:
  - id: h1
    text: "Hint pertama, belum membocorkan jawaban."
  - id: h2
    text: "Hint kedua, lebih spesifik."

flag: "LKS{contoh_flag_unik}"
files:
  - path: public/artifact.txt
    name: artifact.txt
    content_type: text/plain

solution:
  writeup: solution/WRITEUP.md
  verify: solution/verify.py

lab:
  type: none
```

Aturan wajib:

- `id` unik dengan format `<PREFIX>-<NNN>`; prefix mengikuti kategori.
- `slug` unik dan sama dengan nama folder.
- `category` dan `difficulty` sama dengan path folder.
- `points`, jika ditulis, harus sama dengan konfigurasi difficulty.
- Flag berformat `LKS{...}` dan unik di seluruh katalog. Isi flag hanya `A-Z`, `a-z`, `0-9`, `_`, `-`, `:`, `.`, `@`, dan `+`, panjang 4–80 karakter.
- Flag tidak boleh muncul sebagai teks polos di metadata, hint, file publik, writeup, atau verifier. Challenge encoding, forensics, dan kriptografi boleh memuat data yang harus didekode/dekripsi atau dianalisis untuk memperoleh flag; itu adalah inti challenge dan harus dijelaskan di writeup. Validator memindai file publik dan folder `solution/` untuk byte flag literal.
- Setiap hint harus bertahap dan tidak boleh langsung berisi flag.
- `WRITEUP.md` memuat expected solution yang sesuai dengan verifier, tanpa menulis flag literal. Gunakan placeholder seperti `LKS{<flag hasil verifier>}` atau instruksi menjalankan verifier.
- `verify.py` harus dapat dijalankan dari root proyek, tidak mengakses jaringan publik, dan membuktikan bahwa flag dapat diperoleh dari artefak atau lab. Kontraknya: exit code `0` dan mencetak flag yang diperoleh pada baris terakhir. Verifier harus memperoleh flag dari artefak atau lab, bukan dari literal flag di source.
- Untuk challenge `lab.type: service`, verifier boleh menghubungi target loopback lab yang tercantum di metadata, tetapi tidak boleh mengakses host filesystem di luar folder challenge.
- Tidak boleh ada dua challenge dengan artefak identik yang hanya berbeda nama file atau nilai input. Variasi harus mengubah konsep, mekanisme, atau langkah analisis.
- Writeup harus menjelaskan learning objectives dan langkah yang dapat direproduksi.

Quality gate otomatis dijalankan oleh:

- `scripts/validate_challenges.py` — schema, unique ID/slug/flag, distribusi, aset, path aman, larangan kebocoran di metadata, file publik, writeup, dan verifier.
- `scripts/verify_challenges.py` — memeriksa jumlah, ID/flag unik, distribusi, metadata, artefak, writeup 9 heading, verifier, seeding database sementara + HMAC, lalu menjalankan `verify.py` dan mencocokkan baris terakhir output dengan flag di `challenge.yml`. Dengan `--with-labs`, script menjalankan lab yang belum aktif lewat `lab_manager.py` dan menghentikan hanya lab yang dijalankannya.
- tests backend — memastikan flag tersimpan sebagai HMAC dan tidak muncul di API publik, serta menguji loader, seed parsial/idempotensi, integritas artefak, verifier, dan kebocoran flag untuk Web, Forensics, Cryptography, Reverse Engineering, dan Pwn.

Pemeriksaan manual tetap dilakukan untuk:

- apakah difficulty sesuai,
- apakah deskripsi terlalu mudah atau terlalu membocorkan,
- apakah writeup cocok dengan intended solution,
- apakah challenge benar-benar berbeda dari challenge lain.

### 8.1 Rencana challenge per kategori

Setiap kategori memiliki 15 challenge dengan konsep yang berbeda:

| Kategori | Easy (5) | Medium (5) | Hard (3) | Expert (2) |
|---|---|---|---|---|
| Web | HTTP dasar, header, cookie, robots/source disclosure | IDOR, path traversal, auth bypass, upload, API | SQLi bertahap, XSS terbatas, misconfiguration | Rantai multi-langkah, analisis source/API |
| Forensics | Identifikasi file, metadata, EXIF, strings, signature | Hidden data, arsip, log, artefak browser | PCAP, DNS, email | Timeline korelasi, integritas multi-artefak |
| Cryptography | Base64, hex, binary, Caesar, substitusi | XOR, frequency analysis, identifikasi hash, verifikasi hash | Implementasi lemah, RSA dasar | RSA multi-langkah, penalaran kriptografis |
| Reverse Engineering | Identifikasi binary, strings, alur dasar, input check | Static analysis, fungsi, conditional, puzzle binary | Dynamic analysis, control flow, validasi input | Multi-fungsi, anti-analysis sederhana, analisis mendalam |
| Pwn | Memori dan stack, input handling, secure coding | Buffer boundary, integer overflow, debugging | Ret2win/ROP dasar, format string terbatas | Rantai eksploitasi multi-tahap, mitigasi dan bypass |
| OSINT | Investigasi informasi publik, username, website | Domain, DNS, WHOIS, metadata publik | Geolokasi, media sosial simulasi, jejak digital | Korelasi bukti, rekonstruksi timeline, dokumen publik |

Semua data OSINT memakai identitas, akun, domain, dan artefak fiktif. Tidak ada data pribadi orang sungguhan. Challenge dengan layanan rentan hanya berjalan di lab Docker terisolasi.

---

## 9. Keamanan dan isolasi lab

### 9.1 Platform

- Default bind `127.0.0.1`; tidak ada port yang dibuka ke `0.0.0.0` tanpa perubahan konfigurasi sadar.
- Flag asli hanya ada di `challenge.yml` server-side dan diturunkan menjadi HMAC di database. Frontend, API publik, log, dan respons submit tidak memuat flag atau hash.
- `SESSION_SECRET` dan `FLAG_PEPPER` berasal dari `.env`, tidak ada di repo. Startup gagal bila nilainya masih `CHANGE_ME` atau terlalu pendek.
- Password di-hash dengan Argon2id. Cookie sesi HttpOnly, SameSite=Lax, dan Secure di HTTPS.
- Semua input divalidasi Pydantic: batas panjang, enum kategori/difficulty, pagination, dan format ID.
- Query database memakai SQLAlchemy parameterized query.
- Markdown dari challenge ditampilkan sebagai teks atau dirender tanpa HTML mentah. Tidak ada `dangerouslySetInnerHTML` untuk konten challenge.
- File download hanya lewat ID terdaftar; path di-resolve dan dipastikan berada di bawah `challenges/<category>/<difficulty>/<slug>/public/`. Symlink ditolak.
- Security header: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, CSP yang membatasi script ke origin sendiri.
- CORS hanya mengizinkan `FRONTEND_ORIGIN` saat mode pengembangan. Produksi lokal memakai origin yang sama melalui Nginx.
- Error internal tidak mengembalikan stack trace ke client.
- Rate limit submit per user: default 10 percobaan per 60 detik, dikonfigurasi lewat `.env`.
- Log tidak mencatat flag mentah. Audit hanya menyimpan user, challenge, status benar/salah, dan waktu.

### 9.2 Lab challenge

- Backend web **tidak memiliki akses ke Docker socket**.
- Lab dijalankan oleh script lokal `scripts/lab_manager.py` memakai Docker CLI/Compose dengan profil terpisah (`start`, `stop`, `status`, `logs`, `check`).
- Setiap layanan lab memakai dua container:
  - `lab` (layanan rentan): hanya berada di jaringan Docker internal `lks-<slug>-internal` (`internal: true`); tanpa port yang di-publish ke host; tanpa akses internet; berjalan non-root; `read_only: true` dengan tmpfs; `cap_drop: [ALL]`; `security_opt: [no-new-privileges:true]`; batas 96 MB memori, 64 PID, 0,50 CPU; tidak me-mount host filesystem, Docker socket, atau folder challenge lain.
  - `edge` (proxy TCP tipis tanpa flag): terhubung ke jaringan internal dan jaringan edge; hanya mem-publish `127.0.0.1:<port>:8080` ke loopback; meneruskan koneksi ke `lab:8080`; batas 48 MB memori, 64 PID, 0,25 CPU; `read_only: true`; tanpa environment flag.
- Pemisahan `edge` diperlukan karena Docker Desktop tidak meneruskan port yang di-publish dari jaringan `internal: true`. Container rentan tetap tanpa internet; proxy hanya meneruskan ke `lab:8080`, bukan proxy internet umum, dan tidak memegang flag.
- Flag untuk layanan lab dimasukkan saat runtime lewat environment `LAB_FLAG` dari `lab_manager.py`, bukan ditulis ke image atau folder publik.
- Lab dimatikan dengan `lab_manager.py stop`. Status, health, dan port target ditampilkan dari metadata challenge, bukan dari pemindaian jaringan bebas.
- WEB-014 memakai admin bot host `scripts/xss_bot.mjs` dengan profil Chrome headless baru, hanya menerima origin loopback target, memblokir request ke luar origin challenge, memberi cookie admin dummy khusus origin challenge, dan tidak membaca profil atau environment host.
- Jika Docker tidak tersedia, challenge non-lab tetap dapat dikerjakan; challenge bertipe service ditandai tidak aktif untuk peserta.
- Phase 3E Pwn saat ini seluruhnya offline (`lab.type: none`) dengan binary ELF64 x86-64 yang dianalisis secara statis dan verifier yang tidak mengeksekusi binary. Binary Pwn yang sengaja rentan tidak boleh dijalankan di host; jika kelak ada lab layanan Pwn, ia wajib mengikuti pola isolasi dua container (jaringan internal, edge proxy loopback, non-root, read-only, `cap_drop: ALL`, `no-new-privileges`, batas resource, tanpa Docker socket/host mount) dan diuji aktual saat Docker tersedia.

Batasan jujur: pemilik mesin yang memiliki akses Docker tetap berada di luar model ancaman karena ia mengendalikan host. Isolasi ditujukan untuk mencegah challenge memberi akses host atau saling mengakses data challenge lain, bukan untuk melindungi host dari administratornya sendiri.

### 9.3 Pemisahan rahasia

| Data | Lokasi | Terlihat oleh peserta |
|---|---|---|
| Flag asli | `challenge.yml` (server-side) dan injeksi runtime lab | Tidak lewat API |
| HMAC flag | Database `challenges.flag_hmac` | Tidak |
| Pepper | `.env` | Tidak |
| Artefak publik | `challenges/.../public/` | Ya, lewat endpoint file |
| Writeup | Database setelah seed; tidak memuat flag literal | Hanya setelah solved |
| Konfigurasi lab | `challenge.yml` dan `lab/` | Metadata target saja |

---

## 10. Strategi pengujian dan quality assurance

### 10.1 Backend

- Unit: hashing flag, scoring, aturan hint berurutan, tie-breaker ranking.
- Integrasi API: register/login/logout, submit benar/salah/duplikat, submit tanpa sesi, rate limit, akses review sebelum/sesudah solved, akses hint, filter dan pencarian challenge.
- Keamanan: IDOR antar-user, path traversal pada file download, akses writeup sebelum solved, flag tidak muncul di semua respons publik, `.env` tidak terbaca, input berlebihan ditolak.
- Database: seed idempoten, primary key solve mencegah poin ganda, rollback saat submit gagal.

### 10.2 Frontend

- Vitest untuk komponen dan formatting data.
- Playwright untuk alur utama: register, lihat dashboard, filter challenge, buka hint, submit flag salah, submit flag benar, lihat review, lihat scoreboard.
- Pemeriksaan aksesibilitas dasar: label form, fokus keyboard, kontras warna.

### 10.3 Challenge

- Validator statis untuk seluruh katalog.
- Verifier per challenge untuk membuktikan flag dapat diperoleh.
- Pemeriksaan duplikasi: ID, slug, nama, checksum artefak, dan kemiripan deskripsi.
- Uji manual bergilir untuk challenge Hard dan Expert, dengan checklist yang dicatat di `docs/TESTING.md`.
- Untuk challenge lab: verifier dijalankan terhadap lab yang aktif, lalu lab diuji tidak dapat mengakses filesystem host, Docker socket, internet, atau challenge lain. Pemeriksaan Phase 3A mencakup batas resource, jaringan internal, loopback-only, read-only, non-root, dan tidak adanya mount host.
- `scripts/verify_challenges.py --with-labs` menjalankan verifikasi lengkap 15 challenge Web dan menghentikan lab yang dijalankannya.

### 10.4 Acceptance criteria akhir

- 6 kategori × 15 challenge = 90 challenge aktif.
- Setiap kategori: 5 Easy, 5 Medium, 3 Hard, 2 Expert.
- Seluruh validator lulus dan seluruh verifier challenge lulus.
- Seluruh flag unik dan berformat `LKS{...}`.
- Flag tidak ditemukan di source frontend, API publik, log, atau database dalam bentuk plaintext.
- Dashboard, filter, pencarian, hint, submit, review, dan scoreboard berfungsi end-to-end.
- Poin ganda tidak mungkin; review terkunci sebelum solved.
- Lab berjalan di Docker terisolasi dan hanya bind ke loopback.
- Dokumentasi instalasi, authoring challenge, arsitektur, keamanan, dan pengujian tersedia.
- `docker compose` dapat menjalankan platform dari kondisi bersih.

---

## 11. Roadmap implementasi

### Phase 1 — Architecture (selesai, disetujui)

- Analisis kebutuhan.
- Struktur proyek.
- Pilihan teknologi.
- Model data dan kontrak API.
- Format challenge, keamanan, dan rencana pengujian.

### Phase 2 — Core platform (selesai)

1. Scaffold backend dan frontend.
2. `platform.yml`, konfigurasi `.env`, dan koneksi database.
3. Migrasi tabel.
4. Autentikasi lokal dan sesi.
5. Loader challenge, seed, dan API katalog.
6. Validasi flag, scoring, hint, review, file download.
7. Dashboard, browser, detail challenge, auth, scoreboard di frontend.
8. Fixture challenge sementara untuk menguji alur, bukan bagian katalog akhir.
9. Tes backend dan frontend untuk alur inti.

Kriteria keluar: alur end-to-end berjalan dengan fixture; flag tidak bocor; seluruh tes inti lulus.

Status Phase 2: selesai. Backend, migrasi, seed, skrip validasi, frontend, tes backend (25 tes), unit test frontend (5 tes), build produksi, dan smoke test browser (3 skenario) lulus dengan fixture `WEB-900`. Fixture ini bukan bagian dari katalog final dan akan dinonaktifkan otomatis saat seed katalog lengkap dijalankan.

### Phase 3 — Challenge development

Dikerjakan bertahap per kategori agar kualitas terjaga:

1. **3A Web Exploitation** — 15 challenge, 5 statis dan 10 dengan layanan lab (selesai).
2. **3B Digital Forensics** — 15 challenge statis dengan artefak nyata dan verifier otomatis (selesai).
3. **3C Cryptography** — 15 challenge statis dengan artefak dan verifier otomatis (selesai).
4. **3D Reverse Engineering** — 15 challenge dengan binary ELF64 x86-64 nyata dan verifier otomatis (selesai).
5. **3E Pwn** — 15 challenge offline dengan binary ELF64 x86-64, beragam mitigasi, kebijakan isolasi lab, dan verifier otomatis (selesai).
6. **3F OSINT** — 15 challenge dengan korpus data fiktif.

Setiap batch selesai hanya jika validator, verifier, dan pemeriksaan duplikasi lulus. Writeup dan learning objectives ditulis bersama challenge, bukan ditunda.

Status Phase 3A: selesai. Lima belas challenge Web (WEB-001 sampai WEB-015) sudah di-seed ke database demo, seluruh validator dan verifier lulus, lab Docker terisolasi berjalan di loopback, serta backend, frontend, build produksi, E2E, dan seed parsial Web sudah diuji. Detail ada di `docs/WEB_EXPLOITATION.md`.

Status Phase 3B: selesai. Lima belas challenge Digital Forensics (FOR-001 sampai FOR-015) memiliki artefak publik, metadata lengkap, tiga hint bertahap, writeup sembilan bagian, dan verifier otomatis berbasis library standar Python. Seluruh challenge bersifat statis tanpa lab Docker dan telah di-seed secara parsial ke database demo tanpa mengubah challenge atau progres Web. Validator katalog, `verify_challenges.py --category forensics`, 35 tes backend pada saat penyelesaian, typecheck, unit test, dan build frontend lulus. Detail ada di `docs/DIGITAL_FORENSICS.md`.

Status Phase 3C: selesai. Lima belas challenge Cryptography (CRY-001 sampai CRY-015) bersifat statis tanpa lab Docker dengan artefak publik, metadata lengkap, tiga hint bertahap, writeup sembilan bagian, dan verifier otomatis berbasis library standar Python. Seluruh challenge telah di-seed secara parsial ke database demo tanpa mengubah challenge atau progres Web/Forensics. Validator katalog, `verify_challenges.py --category cryptography` (10 PASS statis, 15 PASS verifier, 0 FAIL, 0 SKIP), 42 tes backend (termasuk 7 tes Phase 3C), typecheck, unit test, build frontend, serta regresi Web dan Forensics lulus. Detail ada di `docs/CRYPTOGRAPHY.md`.

Status Phase 3D: selesai. Lima belas challenge Reverse Engineering (REV-001 sampai REV-015) bersifat statis tanpa lab Docker dengan 15 binary ELF64 x86-64 (satu di antaranya Rust PIE dinamis) dan satu `run_note.txt`, metadata lengkap, tiga hint bertahap, writeup sembilan bagian, dan verifier otomatis yang membaca serta memvalidasi artefak. Seluruh challenge telah di-seed secara parsial ke database demo tanpa mengubah challenge atau progres Web/Forensics/Cryptography. Validator katalog dengan alias `--category reverse`, `verify_challenges.py --category reverse` (10 PASS statis, 15 PASS verifier, 0 FAIL, 0 SKIP), 50 tes backend (termasuk 8 tes Phase 3D), typecheck, unit test, build frontend, serta regresi Web, Forensics, dan Cryptography lulus. Detail ada di `docs/REVERSE_ENGINEERING.md`.

Status Phase 3E: selesai. Lima belas challenge Pwn (PWN-001 sampai PWN-015) bersifat offline tanpa lab Docker (`lab.type: none`) dengan 15 binary ELF64 x86-64 hasil build sendiri dan satu `lab_policy.txt`, metadata lengkap, tiga hint bertahap, writeup sembilan bagian, serta verifier statis deterministik yang memeriksa ELF, magic blob, checksum FNV-1a, parameter, dan menginversi transformasi token. Seluruh challenge telah di-seed secara parsial ke database demo tanpa mengubah challenge atau progres Web/Forensics/Cryptography/Reverse Engineering. Validator katalog `--category pwn`, `verify_challenges.py --category pwn` (10 PASS statis, 15 PASS verifier, 0 FAIL, 0 SKIP, Docker lab 0/0), 58 tes backend (termasuk 8 tes Phase 3E), typecheck, unit test, build frontend, serta regresi Web, Forensics, Cryptography, dan Reverse Engineering lulus. Docker daemon tidak tersedia pada lingkungan validasi; karena tidak ada layanan lab Pwn, tidak ada pengujian isolasi container aktual yang diklaim. Detail ada di `docs/PWN.md`.

### Phase 4 — Integration

- Seed seluruh 90 challenge ke database.
- Hubungkan UI ke seluruh data nyata: filter, pencarian, file, hint, review, scoreboard, aktivitas.
- Perluas `lab_manager.py` untuk target lab kategori lain; sepuluh lab Web sudah terdaftar dan teruji.
- Uji alur peserta lengkap.

### Phase 5 — Quality assurance dan dokumentasi

- Uji keamanan dan fungsional.
- Audit kebocoran flag dan path.
- Uji isolasi lab.
- Finalisasi Docker Compose, README, `CHALLENGE_AUTHORING.md`, `SECURITY.md`, dan `TESTING.md`.
- Laporan akhir berisi jumlah challenge, status verifikasi, dan bukti pengujian.

---

## 12. Keputusan yang disetujui

Rancangan ini memakai default berikut:

1. Backend FastAPI + SQLite, frontend React + Vite.
2. Skor 100/250/500/1000, hint gratis, tanpa pengurangan poin.
3. Akun lokal dengan username dan password; scoreboard berisi seluruh akun lokal.
4. Challenge ditulis sebagai folder YAML dengan `verify.py` untuk setiap challenge.
5. Lab rentan hanya untuk challenge yang membutuhkannya, dijalankan lewat Docker profil terpisah dan hanya bind ke loopback.

Rancangan sudah disetujui. Phase 2 selesai; implementasi berlanjut ke Phase 3 secara bertahap sampai Phase 5.
