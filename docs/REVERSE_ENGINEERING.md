# Reverse Engineering — LKS CTF Training Lab 2027

Dokumen ini menjelaskan kategori **Reverse Engineering** Phase 3D: daftar challenge, artefak ELF, cara menjalankan verifier, cara melakukan seeding, cara menjalankan pengujian, dan cara menambah challenge baru. Flag asli setiap challenge hanya disimpan di `challenge.yml`; dokumen ini tidak memuat flag asli.

## 1. Ringkasan kategori

Kategori Reverse Engineering berisi **15 challenge** dengan distribusi **5 Easy, 5 Medium, 3 Hard, 2 Expert**:

- Seluruh challenge berupa artefak ELF64 x86-64 yang dapat dianalisis di folder `challenges/reverse-engineering/<difficulty>/<slug>/public/` dan **tidak memerlukan lab Docker** (`lab.type: none`).
- Total ada **16 file publik**: 15 binary ELF dan satu `run_note.txt` untuk challenge analisis dinamis REV-010.
- Seluruh artefak dibangun secara deterministik dari source latihan di bawah `tmp/rev_phase3d/` (tidak di-commit) menggunakan WSL Ubuntu dengan `gcc`/`g++` 15.2.0 dan `rustc` 1.93.1. Binary utama bersifat statis stripped, kecuali REV-005 dan REV-008 yang sengaja mempertahankan simbol, serta REV-012 yang merupakan binary Rust PIE dinamis.
- Setiap challenge memiliki metadata lengkap, tiga hint bertahap, writeup sembilan bagian, learning objective, dan verifier otomatis berbasis library standar Python.
- Flag disimpan di backend sebagai HMAC-SHA256 dengan `FLAG_PEPPER`; API publik, frontend, artefak publik, writeup, dan `verify.py` tidak memuat flag literal.
- Kategori memakai key platform dan folder `reverse-engineering` agar konsisten dengan katalog, API, dan mekanisme download file. CLI `--category reverse` disediakan sebagai alias yang di-resolve ke `reverse-engineering` tanpa mengubah key platform.

## 2. Daftar 15 challenge

| ID | Nama | Difficulty | Poin | Topik utama | Artefak publik |
|---|---|---|---:|---|---|
| REV-001 | Strings Don't Lie | Easy | 100 | Static strings, `.rodata`, lookup code | `beacon_strings` |
| REV-002 | The Hidden Comparison | Easy | 100 | XOR-obfuscated comparison table | `compare_gate` |
| REV-003 | Follow the Branch | Easy | 100 | Staged branch comparisons, control flow | `branch_path` |
| REV-004 | Byte by Byte | Easy | 100 | Byte transformation inversion | `byte_transform` |
| REV-005 | The Unexpected Function | Easy | 100 | Symbol analysis, hidden helper function | `unexpected_module` |
| REV-006 | The Encoded Routine | Medium | 250 | Per-index add, rotate, XOR routine | `routine_engine` |
| REV-007 | Stack of Clues | Medium | 250 | Stack frame, shuffled pieces, arguments | `stack_assembler` |
| REV-008 | The Compiler's Fingerprint | Medium | 250 | ELF `.comment`, FNV-1a key derivation | `compiler_print` |
| REV-009 | State Machine | Medium | 250 | FSM transition graph, decoy edges | `fsm_runner` |
| REV-010 | Dynamic Clues | Medium | 250 | Runtime observation, structured data | `dyn_probe`, `run_note.txt` |
| REV-011 | Virtual Instructions | Hard | 500 | Custom stack VM, bytecode dispatch | `vm11_runner` |
| REV-012 | The Optimized Maze | Hard | 500 | Optimized stripped Rust PIE, xorshift64 | `maze12_optimized` |
| REV-013 | Multi-Layer Transformation | Hard | 500 | Nibble S-box, rotation, LCG, reversal | `layer13_transform` |
| REV-014 | The Broken Interpreter | Expert | 1000 | Register interpreter, misleading rotate semantics | `interp14_broken` |
| REV-015 | The Final Reconstruction | Expert | 1000 | Stateful four-S-box transformation, LCG selectors | `final15_reconstruct` |

Total poin Reverse Engineering: **5.250 poin** (16 file publik, 45 hint).

### 2.1 Karakteristik binary

- REV-001–REV-004, REV-006–REV-007, REV-009–REV-011, dan REV-013–REV-015: ELF64 static x86-64 stripped.
- REV-005 dan REV-008: ELF64 static x86-64, sengaja tidak di-strip agar simbol seperti `unexpected_gate`, `compiler_signature`, dan `fnv1a` dapat ditemukan saat analisis.
- REV-012: ELF64 PIE dinamis berisi runtime Rust, stripped dan dioptimasi dengan LTO. Binary ini dapat dijalankan di WSL Ubuntu; verifier tetap berjalan statis tanpa mengeksekusinya.
- REV-010 menyertakan `run_note.txt` berisi panduan menjalankan probe di lingkungan terisolasi tanpa jaringan.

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
- Verifier Reverse Engineering hanya memakai library standar Python (`struct`, `hashlib`, `re`, `pathlib`, `sys`).
- Alat pendukung opsional untuk peserta: `file`, `readelf`, `objdump`, `nm`, `strings`, `gdb`, `ltrace`, hex editor, Ghidra, dan Python.
- Artefak dapat dijalankan di lingkungan Linux x86-64/WSL atau container terisolasi tanpa jaringan. REV-012 memerlukan glibc yang kompatibel dengan binary hasil build WSL Ubuntu.
- Tidak diperlukan Docker Engine, Node.js, atau Google Chrome untuk menjalankan challenge maupun verifier Reverse Engineering.
- Database SQLite lokal dan migrasi Alembic.
- File `.env` lokal (tidak di-commit) berisi secret acak; lihat `.env.example`.

## 5. Menjalankan environment dan seeding

Dari root proyek:

```bash
# Siapkan database
.venv/Scripts/python scripts/migrate.py

# Seed hanya kategori Reverse Engineering
.venv/Scripts/python scripts/seed_db.py --category reverse

# Alias yang sama juga menerima nama key platform
.venv/Scripts/python scripts/seed_db.py --category reverse-engineering
```

Seed `--category reverse` di-resolve ke `reverse-engineering` dan hanya memvalidasi serta menyinkronkan challenge kategori tersebut:

- Kategori lain, termasuk challenge Web, Forensics, Cryptography, dan progres peserta, tidak disentuh.
- Seed pertama membuat 15 challenge, 45 hint, dan 16 file; seed ulang tidak membuat duplikat.
- Seed ulang memperbarui 15 challenge dan mempertahankan baris `solves`, `attempts`, `hint_unlocks`, serta akun pengguna.
- Flag di-hash dengan HMAC-SHA256 memakai `FLAG_PEPPER`; database tidak menyimpan flag mentah.
- Fixture `WEB-900` milik katalog Web tetap tidak aktif dan tidak terpengaruh seed Reverse Engineering.

## 6. Menjalankan verifier per challenge

Setiap challenge memiliki `solution/verify.py` yang membaca artefak di `public/`, memvalidasi struktur atau checksum blob, lalu merekonstruksi token dengan decoder/emulator yang sesuai. Verifier tidak memuat flag literal dan mengembalikan exit code `0` hanya bila seluruh bukti valid.

```bash
# Contoh Easy: analisis strings
.venv/Scripts/python challenges/reverse-engineering/easy/rev-001-strings-dont-lie/solution/verify.py

# Contoh Medium: state machine
.venv/Scripts/python challenges/reverse-engineering/medium/rev-009-state-machine/solution/verify.py

# Contoh Hard: bytecode VM
.venv/Scripts/python challenges/reverse-engineering/hard/rev-011-virtual-instructions/solution/verify.py

# Contoh Expert: interpreter register
.venv/Scripts/python challenges/reverse-engineering/expert/rev-014-the-broken-interpreter/solution/verify.py
```

Verifier utama membandingkan baris terakhir output setiap `verify.py` dengan flag di `challenge.yml` tanpa mencetak flag tersebut ke laporan verifikasi.

## 7. Menjalankan validator dan verifier utama

```bash
# Validasi katalog Reverse Engineering (schema, folder, distribusi, flag unik)
.venv/Scripts/python scripts/validate_challenges.py --category reverse

# Pemeriksaan lengkap Reverse Engineering: katalog, metadata, artefak,
# writeup 9 bagian, seeding sementara + idempotensi, dan 15 verifier
.venv/Scripts/python scripts/verify_challenges.py --category reverse
```

`verify_challenges.py` tetap kompatibel dengan Web:

```bash
# Default tetap kategori Web
.venv/Scripts/python scripts/verify_challenges.py

# Dengan lab Docker Web
.venv/Scripts/python scripts/verify_challenges.py --with-labs
```

Pemeriksaan yang dilakukan untuk Reverse Engineering:

1. Loader katalog dan validasi metadata.
2. Jumlah challenge, keunikan ID dan flag.
3. Distribusi difficulty 5/5/3/2 dan kesesuaian poin.
4. Kelengkapan metadata, hint, dan learning objective.
5. Ketersediaan artefak publik dan verifier.
6. Struktur writeup sembilan bagian berurutan.
7. Seeding parsial Reverse Engineering ke database sementara, HMAC flag, dan idempotensi seed ulang.
8. Eksekusi 15 verifier dan pencocokan output dengan flag `challenge.yml`.

Karena kategori Reverse Engineering tidak memiliki lab layanan, ringkasan Docker lab menunjukkan `0/0` target dan seluruh 15 challenge harus `PASS` dengan exit code `0`.

## 8. Menjalankan pengujian

```bash
# Backend: 50 tes (termasuk Phase 3D)
cd backend
../.venv/Scripts/python -m pytest

# Frontend: typecheck, unit test, build
cd frontend
npm run typecheck
npm test
npm run build
```

Cakupan tes Phase 3D di `backend/tests/test_phase3d.py`:

- Katalog 15 challenge Reverse Engineering, distribusi 5/5/3/2, poin, hint, metadata, dan writeup.
- Integritas 16 file publik melalui SHA-256 yang sudah ditetapkan, format ELF64 x86-64, serta pengecekan khusus `run_note.txt`.
- Tidak ada flag literal di metadata deskriptif, hint, writeup, file publik, maupun source verifier.
- Semua 15 verifier dijalankan dan outputnya sama dengan flag di `challenge.yml`.
- Semua 15 verifier menolak artefak yang diubah dan tidak mencetak flag pada kondisi gagal.
- Seed parsial Reverse Engineering idempoten, mempertahankan progres Web/Forensics/Cryptography, dan tidak mengubah kategori lain.
- Integrasi API: daftar/detail tanpa kebocoran flag/writeup/HMAC, hint terbuka sesuai urutan, download file, submit salah/benar, dan review hanya setelah solved.
- Alias `reverse` di-resolve ke `reverse-engineering` tanpa mengubah key platform atau category map.

Status validasi Phase 3D:

- `validate_challenges.py --category reverse`: 15 challenge valid, distribusi 5/5/3/2.
- `verify_challenges.py --category reverse`: 10 PASS pemeriksaan statis, 15 PASS verifier, 0 FAIL, 0 SKIP, Docker lab 0/0.
- Seed `--category reverse` dua kali pada database demo: pertama membuat 15 challenge/45 hint/16 file, kedua memperbarui 15 challenge tanpa duplikat; 61 challenge total, 2 user, 2 solve, 4 attempt, dan 4 hint unlock tetap utuh.
- Backend: 50 tes lulus (42 tes lama + 8 tes Phase 3D).
- Frontend: typecheck lulus, 5 unit test lulus, build produksi lulus.
- Regresi Web: 5 verifier statis PASS, 10 lab SKIP tanpa `--with-labs`, hasil akhir PASS.
- Regresi Forensics dan Cryptography: 15 PASS, 0 FAIL, 0 SKIP untuk masing-masing kategori.

## 9. Menambah challenge Reverse Engineering baru

Struktur folder mengikuti pola:

```text
challenges/reverse-engineering/<difficulty>/rev-<nomor>-<slug>/
├── challenge.yml
├── public/
│   └── <artefak publik>
└── solution/
    ├── WRITEUP.md
    └── verify.py
```

Ketentuan utama:

- ID unik berpola `REV-NNN`, slug dan folder harus cocok, difficulty dan poin harus sesuai `backend/config/platform.yml`.
- `category: reverse-engineering`, `lab: {type: none}`, dan minimal satu file publik terdaftar di `files`.
- Flag memakai format `LKS{...}` dan unik; flag literal tidak boleh muncul di `description`, `scenario`, hint, file publik, writeup, atau `verify.py`.
- Hint bertahap memakai ID valid dan urutan berurutan.
- Writeup wajib memuat sembilan heading berurutan: `1. Challenge Overview`, `2. Objective`, `3. Initial Observation`, `4. Hypothesis`, `5. Analysis`, `6. Tools Used`, `7. Solution Explanation`, `8. Verification`, `9. Learning Points`.
- Verifier membaca artefak dan membangun flag dari bukti; jangan menulis flag literal dan jangan hanya mencari string flag di binary.
- Artefak publik tidak boleh memuat path build lokal atau informasi lingkungan yang tidak relevan.
- Setelah menambah challenge, jalankan validator, verifier utama, tes backend, lalu seed `--category reverse`.

## 10. Catatan keamanan

- Artefak publik sengaja memuat data terobfuscasi, bytecode, tabel, atau petunjuk yang harus dianalisis, tetapi tidak boleh memuat flag dalam teks polos.
- Flag asli hanya ada di `challenge.yml` (tidak dikirim ke frontend) dan di-hash di database.
- Jalankan artefak yang belum dikenal hanya di lingkungan terisolasi tanpa jaringan. Untuk REV-010, ikuti `run_note.txt` dan jangan me-mount Docker socket atau host filesystem.
- Path file divalidasi tetap berada di bawah folder challenge dan hanya file terdaftar yang dapat diunduh.
- Verifier dijalankan lokal oleh instruktur/penguji; output verifier tidak ditampilkan oleh `verify_challenges.py`.
- Jangan commit `.env`, `data/`, database, atau file sementara generator/source build di `tmp/`.
