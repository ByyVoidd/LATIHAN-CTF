# Orphan in the Zip

## 1. Challenge Overview

`evidence_bundle.zip` hanya menampilkan dua file di central directory, padahal handover form menyebut tiga file. Satu entri dihapus dari central directory tetapi local file header dan datanya masih ada di raw bytes.

## 2. Objective

Memulihkan entri ZIP orphan di luar central directory, mendekompresi isinya, lalu menyusun flag dari `operator`, `token_a`, dan `token_b`.

## 3. Initial Observation

- `zipfile` hanya membaca entri yang terdaftar di central directory: `notes/readme.txt` dan `photos/inventory.csv` (dua file).
- Notes menyatakan expected files: 3.
- Raw bytes dapat dipindai untuk signature `PK\x03\x04` (local file header).

## 4. Hypothesis

Entri ketiga memiliki local file header utuh: signature, versi, flag, metode kompresi, CRC, ukuran terkompresi, nama, extra, lalu payload. Karena tidak ada di central directory, `zipfile` tidak menampilkannya, tetapi parsing manual dapat merekonstruksinya.

## 5. Analysis

1. Buka arsip dengan `zipfile` untuk mengambil daftar nama central directory dan memverifikasi kedua entri terdaftar tidak rusak.
2. Pindai raw bytes untuk `PK\x03\x04`.
3. Untuk setiap local header, baca field 30 byte (`<HHHHHIIIHH` setelah signature) untuk mendapatkan `flags`, `method`, `crc`, `compressed_size`, `name_len`, dan `extra_len`.
4. Ambil nama dari offset +30 sepanjang `name_len`. Jika nama tidak ada di central directory, dekode payload (`method 8` → `zlib.decompress(payload, -15)` atau `method 0` → raw).
5. Nama orphan: `deleted/audit_export.txt`; isinya:
   - `operator=Dewi`
   - `ticket=IR-4410`
   - `token_a=ghost`
   - `token_b=archive`
6. Lowercase-kan ketiga bagian lalu susun `LKS{<operator>_<token_a>_<token_b>}`.

## 6. Tools Used

- Python (`struct`, `zlib`, `zipfile`)
- `zipdetails` / hex editor

## 7. Solution Explanation

Central directory adalah indeks yang dipakai pembaca ZIP; menghapus entri di sana tidak menghapus data lokal. Ini teknik yang sering dipakai untuk menyembunyikan file dalam arsip. Verifier memvalidasi CRC payload orphan dan memeriksa field `ticket` sebagai pengikat agar data yang dipulihkan benar milik kasus ini.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/medium/for-008-orphan-in-the-zip/solution/verify.py
```

Verifier memulihkan entri orphan dari raw bytes, memvalidasi CRC, membaca key=value, dan mencetak flag. Exit code `0` berarti entri `deleted/audit_export.txt` berhasil dipulihkan.

## 9. Learning Points

- Struktur ZIP memisahkan local file header dan central directory.
- Menghapus entri central directory bukan berarti data hilang dari file.
- Jenis kompresi (stored/deflate) dan CRC membantu memvalidasi hasil carving.
