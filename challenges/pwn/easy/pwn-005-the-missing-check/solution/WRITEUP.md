# The Missing Check

## 1. Challenge Overview

`missing_check` adalah ELF64 x86-64 statis non-PIE stripped. `main` menyimpan struct berisi tabel 8 byte dan guard `0x42`, memeriksa `idx < 0`, lalu langsung membaca `table[idx]` tanpa batas atas.

## 2. Objective

Menunjukkan akses out-of-bounds yang mencapai guard dan memulihkan token dari `PWN005MC` untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 statis non-PIE, stripped.
- String `missing upper bound accepted` dan pesan indeks negatif terlihat.
- Tidak ada pemeriksaan `idx >= 8` sebelum akses tabel.
- Blob `PWN005MC` unik dengan total 32 byte di `.rodata`.

## 4. Hypothesis

Indeks 8 akan membaca byte tepat setelah tabel, yaitu guard 0x42, sehingga `win()` dipanggil. Token tidak bergantung pada indeks runtime dan dapat dipulihkan dari blob dengan mengikuti shift.

## 5. Analysis

1. Identifikasi ELF dan buka `main` untuk melihat struct tabel serta guard.
2. Perhatikan pemeriksaan hanya `idx < 0`; indeks 8 lolos dan membaca memori setelah tabel.
3. Cocokkan guard dengan nilai 0x42 yang menjadi syarat pemanggilan `win`.
4. Ekstrak `PWN005MC`: length di offset 8, shift di offset 9, key di offset 10, target di offset 12..27, checksum di offset 28..31.
5. Verifikasi FNV-1a atas 28 byte pertama.
6. Untuk `i < length`, ambil `target[(i + shift) % length] ^ key`. Hasilnya token `bounds_742`.
7. Susun flag dengan pola `LKS{pwn_<token>}`.

## 6. Tools Used

- objdump
- Ghidra
- readelf
- Python

## 7. Solution Explanation

Pemeriksaan batas bawah saja tidak melindungi array. Indeks besar dapat menjangkau variabel di sekitarnya. Verifier memvalidasi ELF dan checksum, lalu mengembalikan urutan byte dengan shift dan XOR key.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/easy/pwn-005-the-missing-check/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag hanya saat blob dan checksum valid.

## 9. Learning Points

- Setiap akses array memerlukan pemeriksaan batas bawah dan atas.
- Akses out-of-bounds dapat mengubah alur program tanpa crash langsung.
- Gunakan `size_t` dan validasi `idx >= length` sebelum membaca tabel.
