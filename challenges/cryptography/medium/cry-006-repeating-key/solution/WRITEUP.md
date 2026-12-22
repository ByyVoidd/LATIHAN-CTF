# Repeating Key

## 1. Challenge Overview

`cipher.bin` di-XOR dengan key yang diulang. Panjang key berada antara 4 dan 10 byte, dan known plaintext prefix `INCIDENT REPORT:` tersedia di awal pesan.

## 2. Objective

Menentukan panjang key dan isi key dari known plaintext, mendekripsi seluruh pesan, lalu mengambil recovery phrase untuk membentuk flag.

## 3. Initial Observation

- Prefix plaintext panjangnya 16 karakter dan diketahui pasti.
- Key berulang dengan panjang 4-10 byte.
- Pesan hasil dekripsi seharusnya ASCII dan memuat `recovery phrase=`.

## 4. Hypothesis

Untuk setiap kandidat panjang `L`, byte key ke-`i` dapat dihitung dari `ciphertext[i] XOR prefix[i]` untuk `i < L`. Hanya `L` yang benar yang akan mereproduksi seluruh prefix saat key diulang dan menghasilkan plaintext yang seluruhnya printable.

## 5. Analysis

1. Baca prefix dari `brief.txt` dan ciphertext dari `cipher.bin`.
2. Untuk setiap `L` dari 4 sampai 10:
   - Bentuk key byte dari posisi 0..L-1.
   - Uji ulang key berulang terhadap seluruh prefix.
   - Dekripsi seluruh ciphertext dan periksa apakah semua byte printable ASCII.
3. Kandidat yang valid menghasilkan plaintext `INCIDENT REPORT: outpost relay silent. recovery phrase=orbit-318.` dengan key `K9vault`.
4. Ambil nilai setelah `recovery phrase=` sampai titik. Ganti tanda hubung dengan underscore saat membentuk flag `xor_repeat_<phrase>`.

## 6. Tools Used

- Python
- `xxd` atau hex editor
- Text editor

## 7. Solution Explanation

Repeating-key XOR dengan key pendek rentan terhadap known plaintext. Begitu panjang key diketahui, seluruh key langsung terungkap dari prefix, dan validasi printable ASCII membantu memastikan tidak ada kandidat palsu. Verifier mencoba semua panjang yang diizinkan, memvalidasi prefix dan hasil dekripsi, lalu mengekstrak frasa. Teknik ini adalah langkah awal cryptanalysis XOR sebelum orang beralih ke analisis indeks kecocokan bila prefix tidak diketahui.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/medium/cry-006-repeating-key/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Jika ciphertext berubah, tidak ada kandidat panjang/key yang lolos validasi.

## 9. Learning Points

- Panjang key dan isi key dapat dipisahkan sebagai dua masalah berbeda.
- Known plaintext yang cukup panjang sering cukup untuk memulihkan repeating-key XOR.
- Pemeriksaan printable dan format pesan mengurangi risiko salah menerima kandidat.
