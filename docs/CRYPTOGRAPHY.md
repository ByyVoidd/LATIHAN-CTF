# Cryptography — LKS CTF Training Lab 2027

Dokumen ini menjelaskan kategori **Cryptography** Phase 3C: daftar challenge, artefak, verifier, cara seeding dan validasi, hasil pengujian, serta pertimbangan keamanan. Flag asli setiap challenge hanya disimpan di `challenge.yml`; dokumen ini tidak memuat flag asli.

## 1. Ringkasan kategori

Kategori Cryptography berisi **15 challenge** dengan distribusi **5 Easy, 5 Medium, 3 Hard, 2 Expert** dan total **5.250 poin**:

- Seluruh challenge berupa artefak statis di folder `public/` dan **tidak memerlukan lab Docker** (`lab.type: none`).
- Seluruh challenge dapat diselesaikan secara offline menggunakan Python dan tools standar.
- Setiap challenge memiliki metadata lengkap, tiga hint bertahap, writeup sembilan bagian, learning objectives, dan verifier otomatis berbasis library standar Python.
- Flag disimpan di backend sebagai HMAC-SHA256 dengan `FLAG_PEPPER`; API publik, frontend, artefak publik, writeup, dan source verifier tidak memuat flag asli.
- Challenge mencakup Caesar cipher, transposition, hexadecimal, XOR, layered encoding, repeating-key XOR, frequency analysis, RSA, nonce reuse, hash identification, PKCS#7 padding, Fermat factorization, digital signature, weak PRNG, dan rantai RSA–KDF–XOR.

## 2. Daftar 15 challenge

| ID | Nama | Difficulty | Poin | Topik utama | Artefak publik |
|---|---|---|---:|---|---|
| CRY-001 | Alphabet in Disguise | Easy | 100 | Caesar cipher | `intercept.txt` |
| CRY-002 | The Reversed Message | Easy | 100 | Route transposition | `route_message.txt` |
| CRY-003 | Hexadecimal Whisper | Easy | 100 | Hex encoding | `transmission.txt` |
| CRY-004 | Repeating Pattern | Easy | 100 | Single-byte XOR | `burst.bin`, `capture_note.txt` |
| CRY-005 | The Forgotten Key | Easy | 100 | Layered Base64 + hex | `wrapped_blob.txt` |
| CRY-006 | Repeating Key | Medium | 250 | Repeating-key XOR | `cipher.bin`, `brief.txt` |
| CRY-007 | Frequency Evidence | Medium | 250 | Classical cryptanalysis | `cipher.txt`, `notes.txt` |
| CRY-008 | RSA Public Clue | Medium | 250 | Small-parameter RSA | `rsa_case.txt` |
| CRY-009 | The Nonce Reuse | Medium | 250 | Stream cipher nonce reuse | `nonce_case.txt` |
| CRY-010 | Hash or Cipher? | Medium | 250 | Hash identification | `digests.txt`, `candidates.txt` |
| CRY-011 | Broken Padding | Hard | 500 | PKCS#7 padding validation | `transcript.json`, `case.txt` |
| CRY-012 | RSA Factorization Puzzle | Hard | 500 | Fermat factorization | `modulus.txt` |
| CRY-013 | Signature Under Suspicion | Hard | 500 | RSA PKCS#1 v1.5 signature | `bundle.json` |
| CRY-014 | The Weak Randomness | Expert | 1000 | Weak PRNG seed recovery | `tokens.json` |
| CRY-015 | Cryptographic Chain Reaction | Expert | 1000 | RSA + SHA-256 KDF + XOR commitment | `case_bundle.json`, `brief.txt` |

Total: **15 challenge**, **21 file artefak publik**, **45 hint**, **5.250 poin**.

## 3. Distribusi difficulty dan poin

| Difficulty | Jumlah | Poin per challenge | Subtotal |
|---|---:|---:|---:|
| Easy | 5 | 100 | 500 |
| Medium | 5 | 250 | 1.250 |
| Hard | 3 | 500 | 1.500 |
| Expert | 2 | 1000 | 2.000 |
| **Total** | **15** |  | **5.250** |

## 4. Learning objectives

Secara bertahap peserta mempelajari:

- **Easy (CRY-001–CRY-005):** memahami cipher klasik, transposition, encoding hexadecimal/Base64, operasi XOR, dan perbedaan mendasar antara encoding dan encryption.
- **Medium (CRY-006–CRY-010):** menerapkan known-plaintext reasoning, frequency analysis, dasar RSA, dampak nonce reuse, serta identifikasi dan verifikasi hash.
- **Hard (CRY-011–CRY-013):** menganalisis padding oracle secara offline, memahami kelemahan faktorisasi prima berdekatan, dan memverifikasi digital signature serta integritas pesan.
- **Expert (CRY-014–CRY-015):** memahami risiko PRNG berentropi rendah dan menggabungkan beberapa primitif kriptografi secara bertahap dengan validasi commitment.

Model ancaman selalu berupa simulasi lokal. Tidak ada instruksi yang mengarahkan peserta menyerang layanan nyata atau memprediksi token autentikasi sistem sungguhan.

## 5. Inventaris artefak

| ID | Artefak | Isi utama |
|---|---|---|
| CRY-001 | `public/intercept.txt` | Ciphertext Caesar dan catatan arah dekripsi |
| CRY-002 | `public/route_message.txt` | Ciphertext route transposition dan parameter grid |
| CRY-003 | `public/transmission.txt` | Payload hexadecimal |
| CRY-004 | `public/burst.bin`, `public/capture_note.txt` | Byte XOR satu key dan known plaintext `LOG:` |
| CRY-005 | `public/wrapped_blob.txt` | Nilai Base64 berlapis dengan lapisan hex |
| CRY-006 | `public/cipher.bin`, `public/brief.txt` | Ciphertext repeating-key XOR dan known prefix |
| CRY-007 | `public/cipher.txt`, `public/notes.txt` | Teks substitusi monoalfabetik dan petunjuk |
| CRY-008 | `public/rsa_case.txt` | Modulus kecil, eksponen publik, ciphertext |
| CRY-009 | `public/nonce_case.txt` | Dua ciphertext dengan keystream sama dan plaintext pertama |
| CRY-010 | `public/digests.txt`, `public/candidates.txt` | Empat digest dan lima kandidat token |
| CRY-011 | `public/transcript.json`, `public/case.txt` | Transcript status padding PKCS#7 offline |
| CRY-012 | `public/modulus.txt` | Modulus RSA dengan prima berdekatan |
| CRY-013 | `public/bundle.json` | Public key dan empat record signature |
| CRY-014 | `public/tokens.json` | Enam token observasi, jendela seed, deskripsi generator |
| CRY-015 | `public/case_bundle.json`, `public/brief.txt` | RSA, stream cipher SHA-256, dan commitment |

Checklist artefak:

- Semua file tersedia dan tidak kosong.
- Hash SHA-256 21 artefak dipatok di `backend/tests/test_phase3c.py` untuk mendeteksi perubahan tidak sengaja.
- Tidak ada flag literal yang tertanam di file publik, metadata deskriptif, hint, writeup, atau source verifier.
- Artefak challenge yang bersifat kriptografis memang memuat data terenkode/terenkripsi (misalnya ciphertext, digest, transcript); flag hanya diperoleh setelah proses kriptografis yang benar.

## 6. Arsitektur verifier

Setiap challenge memiliki `solution/verify.py` yang berdiri sendiri dan hanya memakai library standar Python. Kontrak verifier sama dengan kategori lain:

1. Membaca artefak dari `public/`.
2. Memvalidasi format dan parameter yang diperlukan.
3. Melakukan perhitungan/pemulihan yang menjadi inti challenge.
4. Mencetak flag yang diperoleh pada baris terakhir.
5. Mengembalikan exit code `0` hanya jika seluruh validasi berhasil.

Contoh verifier:

```bash
.venv/Scripts/python challenges/cryptography/easy/cry-001-alphabet-in-disguise/solution/verify.py
.venv/Scripts/python challenges/cryptography/hard/cry-011-broken-padding/solution/verify.py
.venv/Scripts/python challenges/cryptography/expert/cry-015-cryptographic-chain-reaction/solution/verify.py
```

`verify_challenges.py` menjalankan setiap verifier dan mencocokkan baris terakhir output dengan flag di `challenge.yml` tanpa mencetak flag pada laporan utama. Semua verifier juga diuji dengan artefak yang dirusak; verifier harus menolak dan tidak boleh mencetak flag.

## 7. Seeding dan validasi

Dari root proyek:

```bash
# Validasi katalog Cryptography
.venv/Scripts/python scripts/validate_challenges.py --category cryptography

# Pemeriksaan lengkap: katalog, metadata, artefak, writeup, seeding sementara, 15 verifier
.venv/Scripts/python scripts/verify_challenges.py --category cryptography

# Seed hanya kategori Cryptography ke database lokal
.venv/Scripts/python scripts/seed_db.py --category cryptography
```

Seed `--category cryptography` bersifat parsial dan idempoten:

- Hanya memvalidasi dan menyinkronkan challenge Cryptography.
- Seed pertama membuat 15 challenge, 45 hint, dan 21 file.
- Seed ulang memperbarui 15 challenge tanpa membuat duplikat.
- Challenge Web dan Forensics, akun pengguna, `solves`, `attempts`, serta `hint_unlocks` yang sudah ada tidak diubah.

## 8. Hasil pengujian Phase 3C

- `validate_challenges.py --category cryptography`: **15 challenge valid**, distribusi **5/5/3/2**.
- `verify_challenges.py --category cryptography`: **10 PASS pemeriksaan statis**, **15 PASS verifier**, **0 FAIL**, **0 SKIP**, Docker lab `0/0`.
- Backend: **42 tes lulus**, termasuk 7 tes Phase 3C di `backend/tests/test_phase3c.py`:
  - katalog, distribusi, poin, hint, metadata, writeup;
  - checksum SHA-256 21 artefak;
  - tidak ada kebocoran flag literal;
  - 15 verifier mencetak flag yang benar;
  - verifier menolak artefak yang dirusak;
  - seed parsial Cryptography idempoten dan mempertahankan Web/Forensics/progres pengguna;
  - integrasi API: daftar, detail, hint, download, submit salah/benar, review terkunci/terbuka, tanpa kebocoran flag.
- Frontend: `npm run typecheck`, 5 unit test, dan `npm run build` lulus.
- Regresi Web: `validate_challenges.py --category web` valid, `verify_challenges.py` default lulus (5 PASS, 10 SKIP tanpa `--with-labs`).
- Regresi Forensics: `validate_challenges.py --category forensics` valid, `verify_challenges.py --category forensics` 15 PASS, 0 FAIL, 0 SKIP.
- Seed database lokal `--category cryptography` dua kali: seed pertama membuat 15 challenge, seed kedua memperbarui 15 challenge tanpa duplikat; data Web, Forensics, pengguna, dan solve lama tetap utuh.

## 9. Pertimbangan keamanan

- Flag asli tidak boleh ditulis di `public/`, writeup, verifier, README, atau dokumentasi. Backend hanya menyimpan HMAC-SHA256 dengan `FLAG_PEPPER`.
- Metadata deskriptif hanya memuat pola placeholder, bukan flag final.
- Semua skenario kriptografi bersifat edukasional dan offline. RSA dengan modulus kecil, XOR satu byte, nonce reuse, PRNG seed timestamp, dan padding oracle adalah contoh kelemahan yang dijelaskan secara konseptual, bukan rekomendasi penggunaan.
- Visualisasi padding oracle di CRY-011 berupa transcript statis; tidak ada layanan oracle yang diekspos.
- Verifier tidak mengakses jaringan dan tidak bergantung pada layanan eksternal.
- Jangan commit `.env`, database lokal `data/`, file sementara generator, atau kunci privat yang dipakai untuk membuat artefak simulasi.

## 10. Menambah challenge Cryptography baru

Struktur folder mengikuti pola:

```text
challenges/cryptography/<difficulty>/cry-<nomor>-<slug>/
├── challenge.yml
├── public/
│   └── <artefak publik>
└── solution/
    ├── WRITEUP.md
    └── verify.py
```

Ketentuan utama:

- ID unik berpola `CRY-NNN`; slug, folder, difficulty, dan poin harus cocok dengan `backend/config/platform.yml`.
- `category: cryptography`, `lab: {type: none}`, dan minimal satu file publik terdaftar.
- Flag unik berformat `LKS{...}` dan tidak boleh muncul literal di file publik, metadata, hint, writeup, atau verifier.
- Tiga hint bertahap dengan ID valid dan urutan benar.
- Writeup memuat sembilan heading berurutan: `1. Challenge Overview` sampai `9. Learning Points`.
- Verifier harus memperoleh flag dari artefak, bukan dari literal di source, serta menolak artefak yang salah.
- Setelah menambah challenge, perbarui artefak/hash di test, jalankan validator, verifier utama, backend tests, regresi Web/Forensics, dan seed parsial.
