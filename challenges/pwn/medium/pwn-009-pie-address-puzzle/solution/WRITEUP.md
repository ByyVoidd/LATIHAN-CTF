# PIE Address Puzzle

## 1. Challenge Overview

`pie_address_puzzle` adalah ELF64 x86-64 PIE statis (`static-pie`), stripped. `main` mencetak alamat `win` dan lalu memiliki overflow; `win` mendekode blob `PWN009PZ` dengan delta halaman.

## 2. Objective

Menjelaskan peran PIE dan address leak, lalu memulihkan token dari blob `PWN009PZ` untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 bertipe `DYN` (PIE), stripped, statis dengan `static-pie`.
- String `win address: %p` dan `PIE base recovered` ada di binary.
- Tidak ada canary pada binary ini; fokus pembelajaran adalah PIE dan kebocoran alamat.
- Blob `PWN009PZ` menyimpan delta 32-bit page-aligned di offset 12.

## 4. Hypothesis

Tanpa leak, alamat `win` tidak diketahui; dengan mencetak alamat `win`, load base dapat dihitung. Token dapat diperoleh dengan memakai bagian halaman dari `pie_delta` sebagai dasar byte kunci.

## 5. Analysis

1. Gunakan `readelf -h` dan `checksec` untuk memastikan PIE serta melihat tipe `DYN`.
2. Buka `main`: terdapat `printf("win address: %p\n", &win)`, lalu pembacaan overflow.
3. Amati bahwa alamat runtime = base + offset `win`; selisih alamat memberi load base.
4. Ekstrak `PWN009PZ`: length di offset 8, pie_delta 32-bit di offset 12..15, target di offset 16..31, checksum di offset 32..35.
5. Pastikan `pie_delta` bukan nol dan kelipatan 0x1000, lalu validasi FNV-1a atas 32 byte pertama.
6. Untuk `i < length`, hitung key `((pie_delta >> 12) + i*0x13) & 0xFF` dan XOR dengan target[i]. Hasilnya token `pie_base_647`.
7. Susun flag dengan format `LKS{pwn_<token>}`.

## 6. Tools Used

- checksec
- readelf
- objdump
- Ghidra
- Python

## 7. Solution Explanation

PIE mengacak alamat kode, sehingga exploit yang memakai alamat absolut harus memperoleh base lebih dulu. Verifier memeriksa tipe ELF dan delta page-aligned, lalu memakai delta untuk mendekode token.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/medium/pwn-009-pie-address-puzzle/solution/verify.py
```

Verifier keluar `0` dan mencetak flag hanya jika blob, delta PIE, dan checksum valid serta ELF64 x86-64.

## 9. Learning Points

- PIE mengacak alamat kode berdasarkan load base dan offset.
- Kebocoran satu alamat kode dapat mengungkap base seluruh image.
- Delta halaman dapat menjadi parameter tetap dalam analisis token.
