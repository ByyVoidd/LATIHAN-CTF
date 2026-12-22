# Hexadecimal Whisper

## 1. Challenge Overview

File `transmission.txt` berisi payload yang diklaim sebagai ciphertext, tetapi sebenarnya hanya teks biasa yang direpresentasikan dalam format hexadecimal.

## 2. Objective

Mengubah payload hexadecimal kembali menjadi byte, membaca pesan teks, lalu mengekstrak audit token untuk membentuk flag.

## 3. Initial Observation

- Payload hanya terdiri atas karakter `0-9` dan `a-f`.
- Panjangnya genap sehingga dapat dikelompokkan menjadi pasangan dua digit.
- Catatan menyebut tidak ada key atau operasi enkripsi yang digunakan.

## 4. Hypothesis

Setiap dua digit hexadecimal mewakili satu byte. Jika byte-byte tersebut di-decode sebagai UTF-8, hasilnya adalah teks biasa yang memuat audit token.

## 5. Analysis

1. Baca nilai setelah `payload_hex:`.
2. Kelompokkan menjadi pasangan digit lalu ubah dengan `bytes.fromhex()`.
3. Decode byte sebagai UTF-8.
4. Hasilnya adalah kalimat `encoding is not encryption. audit token: lantern_603.`.
5. Ambil bagian setelah `audit token:` sampai titik, lalu susun flag dengan pola `hex_<token>`.

## 6. Tools Used

- Python (`bytes.fromhex`, `.decode('utf-8')`)
- `xxd` atau utilitas hex lain (opsional)
- Text editor

## 7. Solution Explanation

Hexadecimal adalah encoding basis 16, bukan enkripsi. Encoding hanya mengubah representasi data dan dapat dibalik tanpa key rahasia. Verifier membaca payload, melakukan decode hex dan UTF-8, memastikan kalimat penanda muncul, lalu mengekstrak token dengan regex. Challenge ini melatih kebiasaan memeriksa sifat data sebelum mengasumsikan adanya kriptografi.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/easy/cry-003-hexadecimal-whisper/solution/verify.py
```

Verifier mengembalikan kode `0` dan mencetak flag yang benar. Payload yang bukan hex valid atau tidak memuat penanda akan ditolak.

## 9. Learning Points

- Hex adalah representasi data, bukan algoritma enkripsi.
- Encoding dapat dibalik tanpa key, sedangkan enkripsi yang benar membutuhkan key.
- `bytes.fromhex()` dan decode UTF-8 adalah langkah dasar dalam analisis artefak digital.
