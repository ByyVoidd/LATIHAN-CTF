# Stack Boundary

## 1. Challenge Overview

`stack_boundary` adalah ELF64 x86-64 statis non-PIE yang di-strip. Fungsinya mengisi `char buf[32]` dengan loop `for (i = 0; i <= 32; i++)`, lalu memeriksa guard `0x42` sebelum memanggil `win()`.

## 2. Objective

Membuktikan dampak off-by-one pada batas buffer dan memulihkan token dari blob `PWN002SB` untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 statis non-PIE, stripped, tanpa stack canary.
- Pesan `PWN-002 boundary reader`, `boundary preserved`, dan `stack boundary crossed` muncul.
- Blob `PWN002SB` unik di `.rodata` dengan total 30 byte.
- Guard berada tepat setelah buffer dan dibandingkan dengan nilai satu byte 0x42.

## 4. Hypothesis

Menulis 33 byte akan mengisi semua 32 byte buffer dan satu byte guard. Nilai byte ke-33 (indeks 32) harus 0x42 agar `win()` terpanggil. Token di dalam blob tidak bergantung pada input runtime.

## 5. Analysis

1. Identifikasi ELF dan cari string `boundary reader` untuk menemukan `main`.
2. Perhatikan loop `i <= 32`; ini menulis satu byte melewati batas `buf[32]`.
3. Temukan perbandingan guard dengan `0x42` sebelum pemanggilan `win`.
4. Ambil blob `PWN002SB`: magic 8 byte, length di offset 8, add_key di offset 9, target di offset 10..25, checksum di offset 26..29.
5. Validasi FNV-1a atas 26 byte pertama terhadap checksum little-endian.
6. Untuk setiap byte target sampai `length`, hitung `(target[i] - add_key) & 0xFF`; hasilnya token `boundary_275`.
7. Bentuk flag dengan membungkus token memakai format `LKS{pwn_<token>}`.

## 6. Tools Used

- objdump
- Ghidra
- readelf
- GDB
- Python

## 7. Solution Explanation

Off-by-one terjadi karena kondisi loop memakai `<=` pada batas berukuran 32. Satu byte tambahan cukup untuk mengubah guard. Verifier memeriksa ELF, menemukan blob, memvalidasi checksum, lalu menginversi penambahan add_key modulo 256.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/easy/pwn-002-stack-boundary/solution/verify.py
```

Verifier mencetak flag dan keluar `0` hanya untuk blob yang utuh; perubahan satu byte pada checksum, magic, atau target akan menggagalkan verifier.

## 9. Learning Points

- Kesalahan batas sering hanya berbeda satu operator (`<` versus `<=`).
- Satu byte overflow dapat cukup untuk mengubah variabel keputusan.
- Gunakan sanitizer atau pemeriksaan ukuran eksplisit saat menulis loop input.
