# Postscript Payload

## 1. Challenge Overview

`handbook.png` adalah gambar PNG valid yang ukurannya lebih besar dari kebutuhan pikselnya. Data tambahan disisipkan setelah penanda akhir PNG, yaitu chunk `IEND`.

## 2. Objective

Menemukan batas akhir PNG, melakukan carve pada data setelahnya, membuka arsip ZIP hasil carve, lalu membaca field `job` dan `lot` untuk membentuk flag.

## 3. Initial Observation

- File dapat dibuka sebagai PNG.
- Intake note menyebut adanya file kedua setelah end marker gambar.
- Setelah `IEND`, byte berikutnya adalah `PK\x03\x04`, signature local file header ZIP.

## 4. Hypothesis

Dengan menelusuri struktur chunk PNG (4 byte panjang, 4 byte tipe, data, 4 byte CRC), offset setelah chunk `IEND` adalah awal data ZIP. Potongan byte dari offset itu dapat dibuka sebagai arsip ZIP biasa.

## 5. Analysis

1. Parse chunk PNG hingga `IEND` dan catat offset setelahnya.
2. Ambil `data[iend_end:]`; data dimulai dengan `PK\x03\x04`.
3. Buka hasil carve sebagai ZIP dan baca `recovery/audit.txt`.
4. Ambil `job` (`SPARROW-19`) dan `lot` (`7F3A`), lowercase-kan, lalu susun `LKS{<job>_<lot>}`.

## 6. Tools Used

- Python (`struct`, `zlib`, `zipfile`)
- `unzip`
- `binwalk` (opsional)

## 7. Solution Explanation

Format file tidak selalu berakhir di akhir file. PNG berhenti pada chunk `IEND`, sehingga byte sesudahnya diabaikan viewer tetapi tetap ada di file. Data itu adalah arsip ZIP yang valid. Audit log di dalam arsip memuat dua field yang diminta. Verifier menghitung CRC setiap chunk PNG agar batas `IEND` valid, lalu membuka arsip hasil carve.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/easy/for-003-postscript-payload/solution/verify.py
```

Verifier menemukan akhir PNG, membuka ZIP yang tersisip, membaca `recovery/audit.txt`, dan mencetak flag. Exit code `0` berarti data berhasil di-carve dan divalidasi.

## 9. Learning Points

- Data dapat disisipkan setelah struktur penutup format tanpa merusak tampilan file.
- File carving memanfaatkan signature format, misalnya `PK\x03\x04` untuk ZIP.
- Pemeriksaan ukuran file sering menjadi petunjuk pertama adanya appended data.
