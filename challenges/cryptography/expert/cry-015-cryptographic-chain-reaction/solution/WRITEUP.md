# Cryptographic Chain Reaction

## 1. Challenge Overview

`case_bundle.json` membungkus tiga tahap kriptografis: RSA dengan faktor kecil, keystream SHA-256 berbasis counter yang di-XOR dengan ciphertext, dan commitment SHA-256 untuk verifikasi. Setiap tahap memberi input bagi tahap berikutnya.

## 2. Objective

Memulihkan seed 8-byte ASCII dari RSA, membangun keystream SHA-256 untuk mendekripsi token, memverifikasi commitment, lalu membentuk flag `chain_<token>`.

## 3. Initial Observation

- `stage1_rsa` berisi `n`, `e`, dan `c`; modulus memiliki satu faktor kecil.
- `stage2_stream` mendefinisikan KDF `sha256(seed || counter_be32)` dengan counter mulai 0.
- `stage3_commitment` berisi SHA-256 dari `seed + b'|' + token`.

## 4. Hypothesis

Trial division akan menemukan faktor kecil RSA. Dekripsi RSA menghasilkan integer yang jika diubah ke 8 byte big-endian adalah seed ASCII. Seed tersebut membangun keystream yang mendekripsi ciphertext menjadi pesan bertoken, dan commitment memvalidasi hasil.

## 5. Analysis

1. Faktorkan `n` dengan trial division. Diperoleh faktor kecil `p = 100003` dan `q` yang besar; hitung `phi` dan `d`.
2. Dekripsi `seed_int = pow(c, d, n)`, ubah ke 8 byte big-endian, dan decode ASCII: `cascade!`.
3. Bangun keystream dengan `SHA256(seed || counter_be32)` untuk counter 0, 1, 2, ... sampai panjang ciphertext.
4. XOR ciphertext dengan keystream untuk memperoleh `artifact release; TOKEN=cascade-9184; verify commitment before submitting.`.
5. Ambil token `cascade-9184`, lalu verifikasi `SHA256(seed + b'|' + token)` sama dengan digest di JSON.
6. Ganti tanda hubung dengan underscore dan bentuk flag `chain_<token>`.

## 6. Tools Used

- Python (`pow`, `hashlib.sha256`, `struct` atau `to_bytes`)
- Text editor
- Kalkulator RSA (opsional)

## 7. Solution Explanation

Challenge ini menggabungkan beberapa primitif: kelemahan parameter RSA, hash sebagai KDF/keystream generator, XOR, dan commitment untuk integritas. Setiap tahap harus diselesaikan dan divalidasi sebelum lanjut. Commitment bukan enkripsi; ia hanya memungkinkan verifikasi bahwa seed dan token yang dipulihkan konsisten. Verifier melakukan seluruh rantai dan menolak bila commitment tidak cocok.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/expert/cry-015-cryptographic-chain-reaction/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Jika salah satu tahap salah atau commitment diubah, verifier mengembalikan error.

## 9. Learning Points

- Primitif kriptografi dapat dirangkai: RSA untuk enkapsulasi, hash untuk derivasi keystream, XOR untuk transformasi data.
- Hash dalam rancangan ini berfungsi sebagai KDF dan commitment, bukan enkripsi yang dapat didekripsi.
- Verifikasi tiap tahap dan commitment mengurangi risiko menyusun flag dari hasil yang salah.
