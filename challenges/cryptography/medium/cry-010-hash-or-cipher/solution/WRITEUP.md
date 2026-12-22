# Hash or Cipher?

## 1. Challenge Overview

`digests.txt` memuat empat nilai hash dengan panjang berbeda, dan `candidates.txt` memuat lima kandidat token. Hanya satu record yang merupakan SHA-256, dan hanya satu kandidat yang menghasilkan digest tersebut.

## 2. Objective

Mengidentifikasi record SHA-256 dari panjang digest, mencocokkan kandidat dengan menghitung hash, lalu membentuk flag `hash_sha256_<kandidat>`.

## 3. Initial Observation

- Panjang digest yang muncul adalah 32, 40, 64, dan 128 karakter hex.
- Panjang tersebut sesuai dengan MD5, SHA-1, SHA-256, dan SHA-512.
- Kandidat berupa string kata huruf kecil dan angka yang dipisahkan underscore.

## 4. Hypothesis

Record dengan 64 karakter hex adalah SHA-256. Jika kandidat yang benar ada di daftar, `hashlib.sha256(kandidat.encode()).hexdigest()` harus sama dengan digest SHA-256 tersebut.

## 5. Analysis

1. Baca semua record `record_N: <hex>`.
2. Kelompokkan berdasarkan panjang: 32 (MD5), 40 (SHA-1), 64 (SHA-256), 128 (SHA-512).
3. Ambil record dengan panjang 64, yaitu `record_3`.
4. Untuk setiap kandidat di `candidates.txt`, hitung SHA-256 dan bandingkan dengan `record_3`.
5. Kandidat `amber_410` cocok. Susun flag dengan pola `hash_sha256_amber_410`.

## 6. Tools Used

- Python (`hashlib.sha256`)
- Text editor
- Utilitas checksum (opsional)

## 7. Solution Explanation

Hash adalah fungsi satu arah: kita tidak mendekripsi digest, melainkan menghitung ulang hash dari kandidat dan membandingkannya. Panjang digest membantu mengidentifikasi keluarga algoritma, meskipun dalam praktik konteks dan skema yang dipakai juga harus dipastikan. Verifier memvalidasi panjang keempat record, memilih yang 64 hex, lalu mencari tepat satu kandidat yang cocok.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/medium/cry-010-hash-or-cipher/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Daftar kandidat atau digest yang diubah akan menggagalkan pencocokan.

## 9. Learning Points

- Hash bukan enkripsi; verifikasi dilakukan dengan menghitung ulang digest.
- Panjang digest memberi petunjuk algoritma: MD5 32, SHA-1 40, SHA-256 64, SHA-512 128 karakter hex.
- Perbandingan digest untuk kandidat adalah teknik umum dalam audit dan password cracking offline.
