# Digital Forensics — LKS CTF Training Lab 2027

Dokumen ini menjelaskan kategori **Digital Forensics** Phase 3B: daftar challenge, cara menjalankan verifier, cara melakukan seeding, cara menjalankan pengujian, dan cara menambah challenge baru. Flag asli setiap challenge hanya disimpan di `challenge.yml`; dokumen ini tidak memuat flag asli.

## 1. Ringkasan kategori

Kategori Digital Forensics berisi **15 challenge** dengan distribusi **5 Easy, 5 Medium, 3 Hard, 2 Expert**:

- Seluruh challenge berupa artefak statis di folder `public/` dan **tidak memerlukan lab Docker** (`lab.type: none`).
- Artefak mencakup file signature, PNG chunk, EXIF, arsip ZIP/ZIP orphan, dump biner, manifest SHA-256, dokumen OOXML, log Linux/Windows, database History Chrome, serta capture PCAP.
- Setiap challenge memiliki metadata lengkap, tiga hint bertahap, writeup sembilan bagian, learning objective, dan verifier otomatis berbasis library standar Python.
- Flag disimpan di backend sebagai HMAC-SHA256 dengan `FLAG_PEPPER`; API publik, frontend, artefak publik, dan writeup tidak memuat flag asli.
- Artefak publik Phase 3B bersifat otoritatif dan tidak dibuat ulang; test backend memverifikasi SHA-256 setiap artefak agar perubahan tidak sengaja terdeteksi.

## 2. Daftar 15 challenge

| ID | Nama | Difficulty | Poin | Topik utama | Artefak publik |
|---|---|---|---:|---|---|
| FOR-001 | Double Identity | Easy | 100 | File signature, PNG tEXt | `field_sample.jpg`, `triage_note.txt` |
| FOR-002 | Lens Never Lies | Easy | 100 | EXIF metadata | `checkpoint_photo.jpg`, `photo_brief.txt` |
| FOR-003 | Postscript Payload | Easy | 100 | File carving, appended data | `handbook.png`, `intake.txt` |
| FOR-004 | Strings in the Noise | Easy | 100 | Binary record, XOR | `sensor_dump.bin`, `readme.txt` |
| FOR-005 | One Byte Off | Easy | 100 | SHA-256 manifest | `manifest.sha256`, `triage_note.txt`, `bundle/*.conf` |
| FOR-006 | Three Broken Pieces | Medium | 250 | Split ZIP, ledger analysis | `backup.zip.001`–`.003`, `handover.txt` |
| FOR-007 | The Report That Wasn't | Medium | 250 | DOCX/OOXML metadata | `incident_report.docx`, `request.txt` |
| FOR-008 | Orphan in the Zip | Medium | 250 | ZIP local header carving | `evidence_bundle.zip`, `notes.txt` |
| FOR-009 | Midnight Sudo | Medium | 250 | Linux log correlation | `auth.log`, `syslog`, `triage.txt` |
| FOR-010 | Event 4624 | Medium | 250 | Windows Event XML, PowerShell `-enc` | `README.txt`, `security_events.xml` |
| FOR-011 | Last Tab Open | Hard | 500 | Chrome History SQLite, timeline | `History`, `browser_note.txt` |
| FOR-012 | Packet Drop | Hard | 500 | PCAP, TCP reassembly, multipart HTTP | `capture.pcap`, `capture_notes.txt` |
| FOR-013 | Whisper in the Query | Hard | 500 | DNS exfiltration, HTTP header | `dns_http.pcap`, `case_note.txt` |
| FOR-014 | Clockwork Alibi | Expert | 1000 | Timezone normalization, multi-source timeline | `auth.log`, `events_export.xml`, `History`, `site_note.txt` |
| FOR-015 | Four Corners | Expert | 1000 | Multi-source correlation, decoy filtering | `auth.log`, `capture.pcap`, `report.docx`, `History`, `case_brief.txt` |

Total poin Digital Forensics: **5.250 poin** (42 file artefak publik, 45 hint).

## 3. Distribusi difficulty dan poin

| Difficulty | Jumlah | Poin per challenge | Subtotal |
|---|---:|---:|---:|
| Easy | 5 | 100 | 500 |
| Medium | 5 | 250 | 1.250 |
| Hard | 3 | 500 | 1.500 |
| Expert | 2 | 1000 | 2.000 |
| **Total** | **15** |  | **5.250** |

## 4. Dependensi

- Python 3.12 dan virtual environment proyek (`.venv`) dengan dependency backend di `backend/pyproject.toml`.
- Verifier Forensics hanya memakai library standar Python (`struct`, `zlib`, `zipfile`, `sqlite3`, `xml.etree.ElementTree`, `hashlib`, `re`, `base64`, dan sejenisnya).
- Alat pendukung opsional untuk peserta: `file`, `xxd`, `strings`, `unzip`, `exiftool`, `sqlite3`, Wireshark/`tshark`, dan browser.
- Tidak diperlukan Docker Engine, Node.js, atau Google Chrome untuk menjalankan challenge maupun verifier Forensics.
- Database SQLite lokal dan migrasi Alembic.
- File `.env` lokal (tidak di-commit) berisi secret acak; lihat `.env.example`.

## 5. Menjalankan environment dan seeding

Dari root proyek:

```bash
# Siapkan database
.venv/Scripts/python scripts/migrate.py

# Seed hanya kategori Forensics
.venv/Scripts/python scripts/seed_db.py --category forensics

# Opsional: kategori Web tetap dapat di-seed terpisah
.venv/Scripts/python scripts/seed_db.py --category web
```

Seed `--category forensics` hanya memvalidasi dan menyinkronkan challenge Forensics:

- Kategori lain, termasuk challenge Web dan progres peserta, tidak disentuh.
- Seed pertama membuat 15 challenge, 45 hint, dan 42 file; seed ulang tidak membuat duplikat.
- Seed ulang memperbarui 15 challenge dan mempertahankan baris `solves`, `attempts`, `hint_unlocks`, serta akun pengguna.
- Flag di-hash dengan HMAC-SHA256 memakai `FLAG_PEPPER`; database tidak menyimpan flag mentah.

## 6. Menjalankan verifier per challenge

Setiap challenge memiliki `solution/verify.py` yang membaca artefak di `public/`, merekonstruksi bukti, lalu mencetak flag turunan. Verifier tidak memuat flag literal dan mengembalikan exit code `0` hanya bila seluruh bukti valid.

```bash
# Contoh Easy: PNG tEXt
.venv/Scripts/python challenges/forensics/easy/for-001-double-identity/solution/verify.py

# Contoh Hard: TCP reassembly
.venv/Scripts/python challenges/forensics/hard/for-012-packet-drop/solution/verify.py

# Contoh Expert: korelasi empat artefak
.venv/Scripts/python challenges/forensics/expert/for-015-four-corners/solution/verify.py
```

Verifier utama membandingkan baris terakhir output setiap `verify.py` dengan flag di `challenge.yml` tanpa mencetak flag tersebut ke laporan verifikasi.

## 7. Menjalankan validator dan verifier utama

```bash
# Validasi katalog Forensics (schema, folder, distribusi, flag unik)
.venv/Scripts/python scripts/validate_challenges.py --category forensics

# Pemeriksaan lengkap Forensics: katalog, metadata, artefak,
# writeup 9 bagian, seeding sementara + idempotensi, dan 15 verifier
.venv/Scripts/python scripts/verify_challenges.py --category forensics
```

`verify_challenges.py` tetap kompatibel dengan Web:

```bash
# Default tetap kategori Web
.venv/Scripts/python scripts/verify_challenges.py

# Dengan lab Docker Web
.venv/Scripts/python scripts/verify_challenges.py --with-labs
```

Pemeriksaan yang dilakukan untuk Forensics:

1. Loader katalog dan validasi metadata.
2. Jumlah challenge, keunikan ID dan flag.
3. Distribusi difficulty 5/5/3/2 dan kesesuaian poin.
4. Kelengkapan metadata, hint, dan learning objective.
5. Ketersediaan artefak publik dan verifier.
6. Struktur writeup sembilan bagian berurutan.
7. Seeding parsial Forensics ke database sementara, HMAC flag, dan idempotensi seed ulang.
8. Eksekusi 15 verifier dan pencocokan output dengan flag `challenge.yml`.

Karena kategori Forensics tidak memiliki lab layanan, ringkasan Docker lab menunjukkan `0/0` target dan seluruh 15 challenge harus `PASS` dengan exit code `0`.

## 8. Menjalankan pengujian

```bash
# Backend: 35 tes (termasuk Phase 3B)
cd backend
../.venv/Scripts/python -m pytest

# Frontend: typecheck, unit test, build
cd frontend
npm run typecheck
npm test
npm run build
```

Cakupan tes Phase 3B di `backend/tests/test_phase3b.py`:

- Katalog 15 challenge Forensics, distribusi 5/5/3/2, poin, hint, metadata, dan writeup.
- Integritas 42 artefak publik melalui SHA-256 yang sudah ditetapkan.
- Tidak ada flag literal di metadata deskriptif, hint, writeup, file publik, maupun source verifier.
- Semua 15 verifier dijalankan dan outputnya sama dengan flag di `challenge.yml`.
- Seed parsial Forensics idempoten, mempertahankan progres Web dan Forensics, serta tidak mengubah kategori lain.
- Integrasi API: daftar/detail tanpa kebocoran flag/writeup/HMAC, hint terbuka sesuai urutan, download file, submit salah/benar, dan review hanya setelah solved.

Status validasi Phase 3B:

- `validate_challenges.py --category forensics`: 15 challenge valid, distribusi 5/5/3/2.
- `verify_challenges.py --category forensics`: 10 PASS pemeriksaan statis, 15 PASS verifier, 0 FAIL, 0 SKIP.
- Seed `--category forensics` dua kali: pertama membuat 15 challenge, kedua memperbarui 15 challenge tanpa duplikat; 2 user dan 2 solve Web tetap utuh.
- Backend: 35 tes lulus.
- Frontend: typecheck lulus, 5 unit test lulus, build produksi lulus.

## 9. Menambah challenge Forensics baru

Struktur folder mengikuti pola:

```text
challenges/forensics/<difficulty>/for-<nomor>-<slug>/
├── challenge.yml
├── public/
│   └── <artefak publik>
└── solution/
    ├── WRITEUP.md
    └── verify.py
```

Ketentuan utama:

- ID unik berpola `FOR-NNN`, slug dan folder harus cocok, difficulty dan poin harus sesuai `backend/config/platform.yml`.
- `category: forensics`, `lab: {type: none}`, dan minimal satu file publik terdaftar di `files`.
- Flag memakai format `LKS{...}` dan unik; flag literal tidak boleh muncul di `description`, `scenario`, hint, file publik, writeup, atau `verify.py`.
- Hint bertahap memakai ID valid dan urutan berurutan.
- Writeup wajib memuat sembilan heading berurutan: `1. Challenge Overview`, `2. Objective`, `3. Initial Observation`, `4. Hypothesis`, `5. Analysis`, `6. Tools Used`, `7. Solution Explanation`, `8. Verification`, `9. Learning Points`.
- Verifier membaca artefak dan membangun flag dari bukti; jangan menulis flag literal.
- Setelah menambah challenge, jalankan validator, verifier utama, tes backend, lalu seed `--category forensics`.

## 10. Catatan keamanan

- Artefak publik sengaja memuat bukti tersembunyi, metadata, log, atau capture, tetapi tidak boleh memuat flag dalam teks polos.
- Flag asli hanya ada di `challenge.yml` (tidak dikirim ke frontend) dan di-hash di database.
- Path file divalidasi tetap berada di bawah folder challenge dan hanya file terdaftar yang dapat diunduh.
- Verifier dijalankan lokal oleh instruktur/penguji; output verifier tidak ditampilkan oleh `verify_challenges.py`.
- Jangan commit `.env`, `data/`, database, atau file sementara generator.
