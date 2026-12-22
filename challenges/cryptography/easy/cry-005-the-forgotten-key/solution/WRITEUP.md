# The Forgotten Key

## 1. Challenge Overview

`wrapped_blob.txt` menyebut nilainya sebagai data terenkripsi, tetapi tidak ada key atau nonce. Nilai tersebut sebenarnya melewati dua lapisan Base64 dan satu lapisan hexadecimal.

## 2. Objective

Membuka setiap lapisan encoding secara berurutan sampai muncul teks yang dapat dibaca, lalu mengambil layered word untuk membentuk flag.

## 3. Initial Observation

- Nilai setelah `value=` hanya memakai karakter alfabet Base64 dan diakhiri `=`.
- Tidak ada parameter key, IV, atau nonce di artefak.
- Manifest hanya menyebut istilah "encrypted" tanpa algoritma.

## 4. Hypothesis

Karena semua lapisan bersifat reversibel tanpa rahasia, ini adalah layered encoding. Decode Base64 pertama kemungkinan masih menghasilkan teks Base64; setelah itu hasilnya berupa string hexadecimal yang dapat diubah menjadi teks biasa.

## 5. Analysis

1. Baca nilai setelah `value=` dari `public/wrapped_blob.txt`.
2. Decode Base64 pertama; hasilnya masih berupa string Base64.
3. Decode Base64 kedua; hasilnya berupa string hexadecimal.
4. Decode hexadecimal dengan `bytes.fromhex()` lalu decode UTF-8.
5. Hasilnya adalah `layered word: paperkey_51`.
6. Ambil kata setelah `layered word:` dan susun flag dengan pola `base64_<word>`.

## 6. Tools Used

- Python (`base64`, `bytes.fromhex`)
- Text editor
- Utilitas command line Base64 (opsional)

## 7. Solution Explanation

Base64 mengubah data biner menjadi karakter teks, bukan mengenkripsinya. Karena tidak ada key, siapa pun dapat membalik transformasi tersebut. Verifier membuka dua lapisan Base64 dengan validasi ketat, lalu decode hexadecimal dan memeriksa pola kalimat. Challenge ini menekankan pentingnya menyebut encoding sebagai encoding, bukan encryption.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/easy/cry-005-the-forgotten-key/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Lapisan yang salah urutan atau data yang rusak akan menghasilkan error.

## 9. Learning Points

- Base64 adalah encoding, bukan enkripsi.
- Lapisan encoding dapat dikombinasikan, tetapi tetap tidak menambah kerahasiaan.
- Memeriksa panjang, padding, dan karakter set membantu mengidentifikasi lapisan berikutnya.
