# Pwn — LKS CTF Training Lab 2027

Dokumen ini menjelaskan kategori **Pwn / Binary Exploitation** Phase 3E: daftar challenge, artefak ELF, cara menjalankan verifier, seeding, pengujian, dan cara menambah challenge baru. Flag asli setiap challenge hanya disimpan di `challenge.yml` dan di-hash di database; dokumen ini tidak memuat flag asli maupun token solusi.

## 1. Ringkasan kategori

Kategori Pwn berisi **15 challenge** dengan distribusi **5 Easy, 5 Medium, 3 Hard, 2 Expert**:

- Seluruh challenge berupa artefak offline yang dapat dianalisis secara statis di folder `challenges/pwn/<difficulty>/<slug>/public/` dan **tidak memerlukan lab Docker** (`lab.type: none`).
- Total ada **16 file publik**: 15 binary ELF64 x86-64 dan satu `lab_policy.txt` untuk challenge PWN-014.
- Seluruh binary dibuat sendiri dari source latihan C deterministik di `tmp/pwn_phase3e/` (di-ignore, tidak di-commit) menggunakan WSL Ubuntu dengan `gcc` 15.2.0. Tidak ada binary rentan dari internet, malware, atau executable pihak ketiga yang dipakai.
- Binary dikompilasi stripped (`-O0 -s`), statis (`-static` atau `-static-pie`), dengan beragam profil mitigasi: non-PIE/PIE, NX aktif/nonaktif, stack canary, dan RELRO penuh untuk binary PIE.
- Setiap challenge memiliki metadata lengkap, tiga hint bertahap, writeup sembilan bagian, learning objective, dan verifier otomatis berbasis library standar Python.
- Flag disimpan di backend sebagai HMAC-SHA256 dengan `FLAG_PEPPER`; API publik, frontend, artefak publik, writeup, dan `verify.py` tidak memuat flag literal.
- Kategori memakai key platform `pwn` dengan prefix ID `PWN` dan urutan kategori 5. Alias kategori lama seperti `reverse -> reverse-engineering` tetap dipertahankan.

## 2. Daftar 15 challenge

| ID | Nama | Difficulty | Poin | Fokus pembelajaran | Artefak publik |
|---|---|---|---:|---|---|
| PWN-001 | The Unsafe Input | Easy | 100 | Buffer overflow tanpa batas panjang, guard stack | `unsafe_input` |
| PWN-002 | Stack Boundary | Easy | 100 | Off-by-one pada loop input, batas stack | `stack_boundary` |
| PWN-003 | Integer Confusion | Easy | 100 | Signed/unsigned length confusion | `integer_confusion` |
| PWN-004 | Format String Mystery | Easy | 100 | Format string leak via `printf(buf)` | `format_string_mystery` |
| PWN-005 | The Missing Check | Easy | 100 | Pemeriksaan batas bawah tanpa batas atas | `missing_check` |
| PWN-006 | Return Address Puzzle | Medium | 250 | Offset saved return address dan ret2win | `return_address_puzzle` |
| PWN-007 | Canary Watcher | Medium | 250 | Stack canary dan format string leak | `canary_watcher` |
| PWN-008 | NX Is Watching | Medium | 250 | NX aktif dan konsep ROP | `nx_is_watching` |
| PWN-009 | PIE Address Puzzle | Medium | 250 | PIE, address leak, dan derivasi base | `pie_address_puzzle` |
| PWN-010 | Heap Records | Medium | 250 | Record heap, use-after-free, rekonstruksi data | `heap_records` |
| PWN-011 | Memory Management Maze | Hard | 500 | Double free dan tcache poisoning | `memory_management_maze` |
| PWN-012 | ROP Concept Lab | Hard | 500 | Gadget `pop rdi; ret` dan rantai ROP | `rop_concept_lab` |
| PWN-013 | Binary Mitigation Challenge | Hard | 500 | Kombinasi canary, PIE, NX, full RELRO | `binary_mitigation` |
| PWN-014 | The Isolated Exploit Lab | Expert | 1000 | Kebijakan isolasi lab, loopback-only, non-root, read-only | `isolated_lab`, `lab_policy.txt` |
| PWN-015 | Pwn Mastery | Expert | 1000 | Transformasi multi-tahap: LCG, canary, PIE, ROP | `pwn_mastery` |

Total poin Pwn: **5.250 poin** (16 file publik, 45 hint).

### 2.1 Profil binary dan mitigasi

| ID | Tipe ELF | GNU_STACK / NX | RELRO | Stack canary | Catatan build |
|---|---|---|---|---|---|
| PWN-001 | `EXEC` non-PIE | `RWE` (NX nonaktif) | GNU_RELRO tanpa BIND_NOW | Tidak | `-z execstack`; guard stack dapat ditimpa |
| PWN-002 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Tidak | Loop membaca 33 byte ke buffer 32 byte |
| PWN-003 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Tidak | `atoi` signed diperiksa satu sisi |
| PWN-004 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Tidak | `printf(buf)` dengan format dari pengguna |
| PWN-005 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Tidak | Index tabel hanya dicek terhadap nilai negatif |
| PWN-006 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Tidak | Saved return address dapat ditimpa |
| PWN-007 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Ya | `-fstack-protector-all` |
| PWN-008 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Tidak | `-Wl,-z,noexecstack` |
| PWN-009 | `DYN` PIE | `RW` (NX aktif) | Penuh (`RELRO` + `BIND_NOW`) | Tidak | `-static-pie`; alamat `win` dicetak sebagai leak |
| PWN-010 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Tidak | Tiga record heap dan pembacaan setelah free |
| PWN-011 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Tidak | Pola `free(a); free(b)`, `memset(a, 0, 16)`, lalu `free(a)` |
| PWN-012 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Tidak | Buffer overflow dan parameter gadget 16-bit |
| PWN-013 | `DYN` PIE | `RW` (NX aktif) | Penuh (`RELRO` + `BIND_NOW`) | Ya | Gabungan mitigasi, `-static-pie -fstack-protector-all` |
| PWN-014 | `EXEC` non-PIE | `RW` (NX aktif) | GNU_RELRO tanpa BIND_NOW | Tidak | Validasi target `127.0.0.1:18114` dan kebijakan isolasi |
| PWN-015 | `DYN` PIE | `RW` (NX aktif) | Penuh (`RELRO` + `BIND_NOW`) | Ya | Transformasi LCG multi-tahap |

Seluruh artefak ELF adalah 64-bit little-endian x86-64 (`e_machine = 62`) dan sudah di-strip. PWN-001 sengaja memiliki stack executable agar konsep NX nonaktif dapat dibandingkan dengan PWN-008 yang mengaktifkan NX. PWN-009, PWN-013, dan PWN-015 bertipe `DYN` (PIE) dengan `BIND_NOW`, `FLAGS_1 NOW`, dan `PIE`.

### 2.2 Format blob token

Setiap binary menyimpan satu blob unik di area data baca-saja. Blob diawali magic delapan byte (misalnya `PWN001UI` untuk PWN-001) dan diakhiri checksum FNV-1a 32-bit little-endian atas seluruh body blob. Parameter di dalam body berbeda per challenge dan mengikuti konsep masing-masing (panjang, key, seed, canary, delta PIE, record heap, gadget, port loopback, atau state LCG). Verifier memvalidasi magic, header ELF, panjang blob, checksum, dan parameter sebelum menginversi transformasi untuk memperoleh token.

PWN-014 juga menyertakan `lab_policy.txt` yang memuat kebijakan target `127.0.0.1:18114`, jaringan internal, internet diblokir, tanpa host mount, tanpa Docker socket, read-only, `cap_drop=ALL`, `no-new-privileges`, non-root, dan publish hanya ke loopback. Verifier memeriksa konsistensi kebijakan tersebut pada file teks dan string yang tertanam di binary.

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
- Verifier Pwn hanya memakai library standar Python (`pathlib`, `re`, `struct`, `sys`).
- Alat pendukung opsional untuk peserta: `readelf`, `objdump`, `nm`, `strings`, `gdb`, `checksec`, `ROPgadget`, Ghidra, hex editor, dan Python.
- Artefak dapat dijalankan di lingkungan Linux x86-64/WSL atau container terisolasi tanpa jaringan. Verifier tidak menjalankan binary dan tidak memerlukan Docker Engine.
- Tidak diperlukan Node.js atau Google Chrome untuk menjalankan challenge maupun verifier Pwn.
- Database SQLite lokal dan migrasi Alembic.
- File `.env` lokal (tidak di-commit) berisi secret acak; lihat `.env.example`.

## 5. Menjalankan environment dan seeding

Dari root proyek:

```bash
# Siapkan database
.venv/Scripts/python scripts/migrate.py

# Seed hanya kategori Pwn
.venv/Scripts/python scripts/seed_db.py --category pwn
```

Seed `--category pwn` hanya memvalidasi dan menyinkronkan challenge kategori `pwn`:

- Kategori lain, termasuk Web, Forensics, Cryptography, Reverse Engineering, OSINT, serta progres peserta, tidak disentuh.
- Seed pertama membuat 15 challenge, 45 hint, dan 16 file; seed ulang tidak membuat duplikat.
- Seed ulang memperbarui 15 challenge dan mempertahankan baris `solves`, `attempts`, `hint_unlocks`, serta akun pengguna.
- Flag di-hash dengan HMAC-SHA256 memakai `FLAG_PEPPER`; database tidak menyimpan flag mentah.
- Fixture `WEB-900` dan fixture kategori lain tetap tidak berubah.

## 6. Menjalankan verifier per challenge

Setiap challenge memiliki `solution/verify.py` yang membaca artefak di `public/`, memeriksa header ELF64 x86-64, menemukan magic blob unik, memvalidasi checksum FNV-1a, memvalidasi parameter, lalu menginversi transformasi untuk memperoleh token dan mencetak flag. Verifier tidak memuat flag literal, tidak menjalankan binary, dan mengembalikan exit code `0` hanya bila seluruh bukti valid.

```bash
# Contoh Easy: stack overflow guard
.venv/Scripts/python challenges/pwn/easy/pwn-001-the-unsafe-input/solution/verify.py

# Contoh Medium: stack canary dan format string
.venv/Scripts/python challenges/pwn/medium/pwn-007-canary-watcher/solution/verify.py

# Contoh Hard: mitigasi gabungan
.venv/Scripts/python challenges/pwn/hard/pwn-013-binary-mitigation-challenge/solution/verify.py

# Contoh Expert: kebijakan isolasi lab
.venv/Scripts/python challenges/pwn/expert/pwn-014-the-isolated-exploit-lab/solution/verify.py
```

Verifier utama membandingkan baris terakhir output setiap `verify.py` dengan flag di `challenge.yml` tanpa mencetak flag tersebut ke laporan verifikasi.

> **Keamanan runtime:** binary dalam kategori ini sengaja rentan. Jangan menjalankannya di host produksi atau jaringan nyata. Jika ingin memverifikasi perilaku runtime, gunakan sandbox Linux terisolasi tanpa jaringan, tanpa Docker socket, tanpa host mount, dan tanpa akses ke data pribadi. Analisis statis dan verifier tidak memerlukan eksekusi binary.

## 7. Menjalankan validator dan verifier utama

```bash
# Validasi katalog Pwn (schema, folder, distribusi, flag unik)
.venv/Scripts/python scripts/validate_challenges.py --category pwn

# Pemeriksaan lengkap Pwn: katalog, metadata, artefak, writeup 9 bagian,
# seeding sementara + idempotensi, dan 15 verifier
.venv/Scripts/python scripts/verify_challenges.py --category pwn
```

`verify_challenges.py` tetap kompatibel dengan kategori sebelumnya:

```bash
# Default tetap kategori Web
.venv/Scripts/python scripts/verify_challenges.py

# Kategori lain dan alias lama
.venv/Scripts/python scripts/verify_challenges.py --category forensics
.venv/Scripts/python scripts/verify_challenges.py --category cryptography
.venv/Scripts/python scripts/verify_challenges.py --category reverse
```

Pemeriksaan yang dilakukan untuk Pwn:

1. Loader katalog dan validasi metadata.
2. Jumlah challenge, keunikan ID dan flag.
3. Distribusi difficulty 5/5/3/2 dan kesesuaian poin.
4. Kelengkapan metadata, tiga hint, dan learning objective.
5. Ketersediaan artefak publik, writeup, dan verifier.
6. Struktur writeup sembilan bagian berurutan.
7. Seeding parsial Pwn ke database sementara, HMAC flag, dan idempotensi seed ulang.
8. Eksekusi 15 verifier dan pencocokan output dengan flag `challenge.yml`.

Karena seluruh challenge Pwn bertipe `lab.type: none`, ringkasan Docker lab menunjukkan `0/0` target dan seluruh 15 challenge harus `PASS` dengan exit code `0`. Docker daemon tidak diperlukan untuk verifikasi ini.

## 8. Menjalankan pengujian

```bash
# Backend: 58 tes (termasuk 8 tes Phase 3E)
cd backend
../.venv/Scripts/python -m pytest

# Frontend: typecheck, unit test, build
cd frontend
npm run typecheck
npm test
npm run build
```

Cakupan tes Phase 3E di `backend/tests/test_phase3e.py`:

- Katalog 15 challenge Pwn, distribusi 5/5/3/2, poin, tiga hint, metadata, dan writeup sembilan bagian.
- Integritas 16 file publik melalui SHA-256 yang sudah ditetapkan, format ELF64 little-endian x86-64, tipe `EXEC`/`DYN`, status NX melalui `GNU_STACK`, status RELRO penuh melalui `GNU_RELRO` + `BIND_NOW`/`NOW`, keunikan magic blob, serta isi `lab_policy.txt`.
- Tidak ada flag literal maupun token polos di metadata deskriptif, hint, writeup, file publik, atau source verifier; tidak ada label/path build internal di artefak.
- Semua 15 verifier dijalankan dan outputnya sama dengan flag di `challenge.yml`.
- Semua 15 verifier menolak blob yang checksum-nya diubah dan artefak publik yang dirusak, tanpa mencetak flag pada kondisi gagal.
- Registrasi kategori `pwn` (prefix `PWN`, order 5) dan preservasi alias `reverse -> reverse-engineering`.
- Seed parsial Pwn idempoten, mempertahankan Web/Forensics/Cryptography/Reverse Engineering, user, solves, attempts, hint unlock, dan fixture OSINT.
- Integrasi API: daftar/detail tanpa kebocoran flag/writeup/HMAC, hint terbuka sesuai urutan, download file, submit salah/benar, dan review hanya setelah solved.

Status validasi Phase 3E:

- `validate_challenges.py --category pwn`: 15 challenge valid, distribusi 5/5/3/2, total 5.250 poin.
- `verify_challenges.py --category pwn`: 10 PASS pemeriksaan statis, 15 PASS verifier, 0 FAIL, 0 SKIP, Docker lab 0/0.
- Seed `--category pwn` dua kali pada database demo: pertama membuat 15 challenge/45 hint/16 file, kedua memperbarui 15 challenge tanpa duplikat; challenge kategori lain, pengguna, solve, attempt, dan hint unlock lama tetap utuh.
- Backend: 58 tes lulus (50 tes lama + 8 tes Phase 3E).
- Frontend: typecheck lulus, 5 unit test lulus, build produksi lulus.
- Regresi Web, Forensics, Cryptography, dan Reverse Engineering dijalankan ulang tanpa kegagalan.
- Docker: seluruh challenge Pwn tidak memiliki layanan lab (`lab.type: none`), sehingga tidak ada container yang perlu dijalankan. Docker daemon pada lingkungan validasi tidak tersedia, jadi tidak ada pengujian isolasi container aktual yang diklaim untuk Phase 3E.

## 9. Menambah challenge Pwn baru

Struktur folder mengikuti pola:

```text
challenges/pwn/<difficulty>/pwn-<nomor>-<slug>/
├── challenge.yml
├── public/
│   └── <artefak publik>
└── solution/
    ├── WRITEUP.md
    └── verify.py
```

Ketentuan utama:

- ID unik berpola `PWN-NNN`, slug dan folder harus cocok, difficulty dan poin harus sesuai `backend/config/platform.yml`.
- `category: pwn`; gunakan `lab: {type: none}` untuk challenge offline yang tidak membutuhkan runtime, dan minimal satu file publik terdaftar di `files`.
- Jika challenge benar-benar membutuhkan layanan runtime, gunakan `lab.type: service` dengan target loopback `127.0.0.1:<port>` dan `lab/compose.yml` yang terisolasi: jaringan internal tanpa internet, port hanya melalui edge proxy/loopback, non-root, read-only bila memungkinkan, `cap_drop: ALL`, `no-new-privileges`, batas CPU/memory/PID, tanpa Docker socket, tanpa host bind mount, dan tanpa akses host network. Jangan menjalankan executable rentan langsung di host.
- Flag memakai format `LKS{...}` dan unik; flag literal tidak boleh muncul di `description`, `scenario`, hint, file publik, writeup, atau `verify.py`.
- Hint bertahap memakai ID valid dan urutan berurutan (pola proyek: tiga hint).
- Writeup wajib memuat sembilan heading berurutan: `1. Challenge Overview`, `2. Objective`, `3. Initial Observation`, `4. Hypothesis`, `5. Analysis`, `6. Tools Used`, `7. Solution Explanation`, `8. Verification`, `9. Learning Points`.
- Verifier membaca artefak dan membuktikan token melalui validasi struktur/checksum serta inversi transformasi; jangan menulis flag literal dan jangan hanya mencari string flag di binary.
- Binary harus dibuat sendiri secara deterministik dari source yang dapat direview; artefak publik tidak boleh memuat path build lokal atau label fase internal.
- Setelah menambah challenge, jalankan validator, verifier utama, tes backend, lalu seed `--category pwn`.

## 10. Catatan keamanan

- Binary Pwn sengaja mengandung bug memory-safety untuk latihan. Jangan menjalankannya di host atau jaringan nyata; gunakan sandbox Linux terisolasi tanpa jaringan dan tanpa akses ke file pribadi.
- Flag asli hanya ada di `challenge.yml` (tidak dikirim ke frontend) dan di-hash HMAC-SHA256 di database.
- Artefak publik hanya memuat blob terenkode dan parameter yang harus dianalisis; flag tidak pernah ditulis sebagai teks polos.
- `verify.py` berjalan statis, deterministik, dan tidak mengeksekusi binary rentan.
- PWN-014 mengajarkan kontrol isolasi melalui kebijakan tertulis dan pengecekan string; challenge ini tidak membuka port, tidak menjalankan container, dan tidak memerlukan Docker daemon.
- Jika kelak menambahkan lab layanan Pwn, isolasi Docker wajib diuji aktual saat Docker tersedia dan hasilnya tidak boleh dilaporkan lulus jika daemon tidak tersedia.
- Jangan commit `.env`, `data/`, database, atau file sementara generator/source build di `tmp/`.
