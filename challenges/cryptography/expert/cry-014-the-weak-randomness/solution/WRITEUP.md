# The Weak Randomness

## 1. Challenge Overview

`tokens.json` adalah simulasi offline generator token yang memakai Python `random.Random` (Mersenne Twister) dengan seed berupa Unix timestamp dalam jendela 3 jam. Enam token 32-bit diamati, dan peserta harus memprediksi token berikutnya.

## 2. Objective

Menemukan seed timestamp yang menghasilkan enam token observasi, memprediksi token ketujuh, lalu membentuk flag `weak_mt19937_<next_token>`.

## 3. Initial Observation

- Token berformat 8 digit hex lowercase.
- Jendela seed berada pada 2026-11-18 09:00:00Z sampai 12:00:00Z (10.801 kemungkinan detik).
- Setiap token dihasilkan oleh `rng.getrandbits(32)` berurutan.

## 4. Hypothesis

Jika seed benar, membuat `random.Random(seed)` dan mengambil enam nilai `getrandbits(32)` akan menghasilkan tepat enam token observasi. Setelah itu panggilan ketujuh memberikan token berikutnya.

## 5. Analysis

1. Ubah batas jendela UTC menjadi Unix timestamp detik: 1794992400 sampai 1795003200.
2. Untuk setiap seed dalam rentang tersebut, buat `rng = random.Random(seed)`.
3. Bandingkan enam hasil `rng.getrandbits(32)` dengan token observasi `bcd96171`, `79cae7aa`, `c0b2a46a`, `2fafb550`, `dc811648`, `531f13f0`.
4. Hanya seed `1794997063` (2026-11-18T10:17:43Z) yang cocok.
5. Panggil `rng.getrandbits(32)` sekali lagi dan dapatkan token berikutnya `d23829eb`.
6. Bentuk flag dengan pola `weak_mt19937_<next_token>`.

## 6. Tools Used

- Python (`random`, `datetime`, `json`)
- Text editor
- Kalkulator timestamp (opsional)

## 7. Solution Explanation

Mersenne Twister adalah PRNG yang deterministik dan bukan CSPRNG. Dengan seed ruang kecil seperti timestamp, penyerang dapat mencoba semua kemungkinan seed dan mencocokkan output yang teramati. Setelah state/seed ditemukan, seluruh urutan berikutnya dapat diprediksi. Verifier melakukan brute-force jendela waktu yang sama, memastikan hanya satu seed yang cocok, lalu memprediksi token berikutnya. Semua data adalah simulasi lokal.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/expert/cry-014-the-weak-randomness/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Perubahan token observasi atau jendela seed akan menggagalkan pencarian seed yang unik.

## 9. Learning Points

- Mersenne Twister bukan CSPRNG dan tidak boleh dipakai untuk token keamanan.
- Seed dengan entropy rendah seperti timestamp mudah di-brute-force.
- Gunakan generator kriptografis yang dirancang untuk keamanan dan seed dengan entropy yang memadai.
