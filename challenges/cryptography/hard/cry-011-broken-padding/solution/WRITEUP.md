# Broken Padding

## 1. Challenge Overview

`transcript.json` adalah transcript offline dari endpoint latihan yang memeriksa padding PKCS#7 pada blok ciphertext. Endpoint hanya mengembalikan status valid/invalid, mirip padding oracle pada mode CBC tanpa autentikasi.

## 2. Objective

Memanfaatkan baris-baris valid pada transcript untuk memulihkan intermediate block `D(C2)`, menghitung plaintext asli `P2 = D(C2) XOR C1`, melepas padding, lalu mengambil token.

## 3. Initial Observation

- Blok berukuran 16 byte; ciphertext memiliki IV, C1, dan C2.
- Setiap query berisi `padding_target`, `prev`, `block`, dan `valid`.
- Pada tiap `padding_target` 1..16, hanya ada satu query valid terhadap blok C2.

## 4. Hypothesis

Jika plaintext uji `prev XOR D(C2)` memiliki padding valid sepanjang `k`, maka byte pada posisi `16-k` sampai akhir bernilai `k`. Untuk posisi `idx = 16-k`, byte intermediate dapat dihitung sebagai `D(C2)[idx] = prev[idx] XOR k`.

## 5. Analysis

1. Baca `transcript.json` dan ambil C1, C2, serta daftar query.
2. Untuk setiap `padding_target = k` dari 1 sampai 16, cari query valid dengan `block == C2`.
3. Pada query tersebut, ambil `prev` dan hitung `intermediate[16-k] = prev[16-k] XOR k`.
4. Ulangi sampai seluruh 16 byte intermediate terkumpul. Nilainya adalah `3d4c020e633da77607a41174242cddda`.
5. Hitung plaintext asli blok kedua: `P2 = intermediate XOR C1`. Hasilnya adalah `token=seal7315` diikuti dua byte padding `0x02`.
6. Validasi PKCS#7, lepas dua byte padding, baca token `seal7315`, lalu bentuk flag `padding_<token>`.

## 6. Tools Used

- Python (`json`, XOR byte)
- Text editor
- Pemeriksa padding manual

## 7. Solution Explanation

Padding oracle muncul ketika sistem membedakan error padding dari error lain dan penyerang dapat mengirim ciphertext berulang kali. Di sini oracle tidak berjalan sebagai layanan; transcript sudah menyediakan respons untuk dianalisis. Setiap baris valid mengungkap satu byte intermediate karena posisi padding yang valid diketahui. Setelah intermediate diketahui, plaintext asli diperoleh dengan XOR terhadap blok sebelumnya. Autentikasi ciphertext (misalnya mode AEAD) dan pesan error seragam mencegah kebocoran semacam ini.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/hard/cry-011-broken-padding/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Transcript yang diubah atau padding yang tidak konsisten akan ditolak.

## 9. Learning Points

- PKCS#7 mengisi blok dengan byte bernilai sebesar jumlah padding.
- Validasi padding yang membedakan error dapat menjadi oracle pada CBC tanpa autentikasi.
- Pesan error seragam, autentikasi ciphertext, dan penggunaan mode AEAD adalah pertahanan penting.
