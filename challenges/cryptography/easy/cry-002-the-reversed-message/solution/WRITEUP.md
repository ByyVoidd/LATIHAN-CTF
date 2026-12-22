# The Reversed Message

## 1. Challenge Overview

Pesan lapangan tidak dienkripsi dengan substitusi huruf, melainkan diubah urutannya melalui route transposition: plaintext ditulis dalam grid 7 baris x 5 kolom, lalu setiap kolom dibaca dari bawah ke atas.

## 2. Objective

Membalik proses transposisi, memulihkan pesan tanpa spasi, lalu mengekstrak nama gerbang dan waktu penantian untuk membentuk flag.

## 3. Initial Observation

- `route_message.txt` menyebut grid 7 x 5 dan panjang plaintext 35 huruf.
- Ciphertext juga tepat 35 huruf dan seluruhnya kapital.
- Pembacaan dilakukan kolom demi kolom dari bawah ke atas.

## 4. Hypothesis

Setiap 7 huruf ciphertext adalah satu kolom yang urutannya terbalik. Jika setiap potongan 7 huruf dibalik lalu ditempatkan sebagai kolom, baris-baris grid akan membentuk kalimat perintah yang bermakna.

## 5. Analysis

1. Ambil ciphertext dan bagi menjadi 5 potongan, masing-masing 7 huruf.
2. Balik setiap potongan karena kolom aslinya dibaca dari bawah ke atas.
3. Isi matriks 7 x 5 kolom demi kolom menggunakan potongan yang sudah dibalik.
4. Baca matriks baris demi baris dari kiri ke kanan.
5. Hasilnya memuat `HOLD THE NORTH GATE UNTIL DAWN CODE SILVER`.
6. Nama gerbang adalah `NORTH` dan waktu penantian adalah `DAWN`. Susun flag dengan pola `route_<gerbang>_<waktu>` dalam huruf kecil.

## 6. Tools Used

- Python
- Kertas dan pensil untuk menggambar grid
- Text editor

## 7. Solution Explanation

Transposition cipher mempertahankan huruf asli tetapi mengubah posisinya. Dengan mengetahui dimensi grid dan arah pembacaan, prosesnya dapat dibalik tanpa mencari key rahasia. Verifier mengurai dimensi dari catatan, membentuk matriks, membaca baris, lalu memvalidasi pola instruksi sebelum merakit flag. Pendekatan ini menunjukkan perbedaan mendasar antara transposisi dan substitusi.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/easy/cry-002-the-reversed-message/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Artefak yang rusak atau dimensi yang berubah akan menghasilkan error validasi.

## 9. Learning Points

- Transposition cipher mengubah urutan karakter, bukan identitas karakternya.
- Dimensi grid dan arah pembacaan adalah bagian dari key/parameter transposisi.
- Menuliskan proses sebagai matriks membantu menghindari kesalahan indeks saat membalik transformasi.
