# Alphabet in Disguise

## 1. Challenge Overview

File `intercept.txt` memuat ciphertext yang dihasilkan oleh Caesar cipher: setiap huruf alfabet digeser sejauh nilai tetap, sedangkan spasi dan tanda baca tidak berubah.

## 2. Objective

Menemukan pergeseran yang benar, memulihkan pesan rapat, lalu mengambil kode rapat dan nomor grid untuk membentuk flag.

## 3. Initial Observation

- Ciphertext tetap mempertahankan posisi spasi, titik, dan titik dua.
- Huruf yang muncul semuanya kapital.
- Catatan analis menyatakan bahwa semua huruf memakai pergeseran yang sama.

## 4. Hypothesis

Jika ciphertext digeser ke belakang sebesar 1 sampai 25, hanya satu nilai yang akan menghasilkan kalimat Inggris yang bermakna dan memuat pola `MEETING CODE: ... RENDEZVOUS GRID: ...`.

## 5. Analysis

1. Ambil bagian setelah `CIPHERTEXT:` dari `public/intercept.txt`.
2. Untuk setiap shift 1-25, geser setiap huruf kapital ke belakang sebanyak shift tersebut.
3. Periksa hasilnya dengan pola `MEETING CODE: ([A-Z]+). RENDEZVOUS GRID: (\d+).`.
4. Shift 7 menghasilkan pesan yang benar: kode `AMBER` dan grid `47`.
5. Kecilkan kode dan susun flag sesuai pola `caesar_<kode>_<grid>`.

## 6. Tools Used

- Python (`re`, loop string)
- Text editor
- Kalkulator sederhana atau pensil untuk verifikasi manual

## 7. Solution Explanation

Caesar cipher tidak mengubah frekuensi relatif huruf dan tidak mengubah posisi spasi. Karena ruang kunci hanya 26 kemungkinan, seluruh shift dapat diuji secara langsung. hanya shift 7 yang menghasilkan pesan koheren. Verifier membaca ciphertext, mencoba semua shift, memastikan tepat satu yang cocok, lalu merakit flag dari kode dan angka yang sudah diekstrak.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/easy/cry-001-alphabet-in-disguise/solution/verify.py
```

Verifier mencetak flag yang benar dan keluar dengan kode `0`. Jika ciphertext diubah, tidak ada shift yang menghasilkan pola yang diharapkan sehingga verifier gagal.

## 9. Learning Points

- Substitution cipher klasik seperti Caesar sangat mudah dipecahkan karena ruang kuncinya kecil.
- Pencarian sistematis lebih baik daripada menebak satu nilai shift.
- Memahami perbedaan antara ciphertext, aturan ekstraksi, dan format flag membantu menyelesaikan soal secara deterministik.
