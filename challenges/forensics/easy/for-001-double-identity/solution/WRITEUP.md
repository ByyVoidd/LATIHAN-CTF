# Double Identity

## 1. Challenge Overview

File bukti `field_sample.jpg` diberi ekstensi JPEG oleh skrip intake, tetapi isinya bukan JPEG. File dimulai dengan signature PNG dan menyimpan beberapa chunk `tEXt` yang memuat metadata teks.

## 2. Objective

Menentukan format kontainer sebenarnya dari magic bytes, membaca metadata teks di dalamnya, lalu menyusun flag dari nama format, `Asset`, dan `Custodian`.

## 3. Initial Observation

- Delapan byte pertama file adalah `89 50 4E 47 0D 0A 1A 0A`, signature PNG.
- File tidak diawali `FF D8 FF` sehingga bukan JPEG.
- Triage note meminta format dalam huruf kecil serta nilai `Asset` dan `Custodian` dalam huruf kecil.

## 4. Hypothesis

Karena file adalah PNG yang valid, chunk `tEXt` di dalamnya dapat dibaca dengan menelusuri struktur chunk: panjang 4 byte big-endian, tipe 4 byte, data, lalu CRC 4 byte.

## 5. Analysis

1. Baca signature dan identifikasi format `png`.
2. Telusuri chunk sampai `IEND`.
3. Pada chunk `tEXt`, pisahkan keyword dan value pada byte NUL:
   - `Asset` = `drone-07`
   - `Custodian` = `Raka`
4. Lowercase-kan nilai yang diminta, lalu susun flag dengan pola `LKS{<format>_<asset>_<custodian>}`.

## 6. Tools Used

- Python (`struct`, `zlib`) atau `xxd`
- `file`
- Text editor

## 7. Solution Explanation

Ekstensi file hanya metadata nama, bukan bukti isi. Pemeriksaan magic bytes menunjukkan bahwa intake hanya mengganti nama file PNG menjadi `.jpg`. Struktur PNG menyimpan metadata teks pada chunk `tEXt`; nilai `Asset` dan `Custodian` di dalamnya adalah komponen flag, sedangkan `Software` dan `Comment` bukan bagian dari flag. Verifier membaca chunk, memvalidasi CRC, lalu merakit flag.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/easy/for-001-double-identity/solution/verify.py
```

Verifier memeriksa signature PNG, membaca chunk `tEXt`, dan mencetak flag yang tersusun. Exit code `0` menandakan flag berhasil dibentuk.

## 9. Learning Points

- Magic bytes lebih dapat dipercaya daripada ekstensi file.
- PNG terdiri atas chunk ber-CRC yang dapat memuat metadata teks.
- Metadata dapat membawa informasi yang tidak terlihat di gambar.
