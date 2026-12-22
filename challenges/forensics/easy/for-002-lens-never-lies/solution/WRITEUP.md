# Lens Never Lies

## 1. Challenge Overview

Foto bukti `checkpoint_photo.jpg` memiliki metadata EXIF yang ditulis langsung oleh kamera. Brief investigasi meminta model kamera, waktu pengambilan asli (`DateTimeOriginal`), dan string perangkat lunak.

## 2. Objective

Mengekstrak tiga tag EXIF yang tepat dan menyusunnya menjadi flag dengan tanggal berformat `YYYYMMDD` serta spasi pada nama software dihapus.

## 3. Initial Observation

- File adalah JPEG valid dengan segmen APP1 `Exif\0\0`.
- Brief menegaskan timestamp file sistem operasi tidak dapat diandalkan.
- Ada dua tag tanggal: `DateTime` dan `DateTimeOriginal`; brief meminta waktu pengambilan asli dan menyebut zona kamera UTC+7 tetapi meminta nilai tanggal dipakai apa adanya.

## 4. Hypothesis

Struktur EXIF mengikuti header TIFF di dalam APP1. IFD0 menyimpan `Make`, `Model`, `Software`, dan pointer ke Exif IFD (`0x8769`), sedangkan `DateTimeOriginal` (`0x9003`) berada di Exif IFD.

## 5. Analysis

1. Temukan marker `FF E1` dengan header `Exif\0\0`.
2. Parse header TIFF (`II` atau `MM`), lalu baca IFD0:
   - `Model` (`0x0110`) = `NC-420`
   - `Software` (`0x0131`) = `FieldSync 2.3`
3. Ikuti tag `0x8769` ke Exif IFD:
   - `DateTimeOriginal` (`0x9003`) = `2026:08:14 21:47:05`
4. Ambil tanggal `20260814`, hapus spasi dari Software, lalu susun `LKS{<model>_<tanggal>_<software>}`.

## 6. Tools Used

- `exiftool`
- Python (`struct`)
- Pillow

## 7. Solution Explanation

`DateTime` (`2026:08:14 22:03:19`) dapat berisi waktu perubahan file di kamera, sedangkan `DateTimeOriginal` mencatat saat pengambilan. Brief meminta tanggal dari nilai asli tersebut. Nilai Software ditulis tanpa spasi dan huruf besar-kecil dipertahankan. Verifier mem-parse EXIF secara manual dan merakit flag dari tag tersebut.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/easy/for-002-lens-never-lies/solution/verify.py
```

Verifier membaca APP1, mem-parse IFD0 dan Exif IFD, lalu mencetak flag. Exit code `0` berarti semua tag yang dibutuhkan ditemukan.

## 9. Learning Points

- EXIF menyimpan metadata yang berasal dari perangkat, bukan dari nama file.
- `DateTimeOriginal` dibedakan dari `DateTime` dan timestamp filesystem.
- Zona waktu dan format tanggal harus dibaca cermat sebelum menyusun jawaban.
