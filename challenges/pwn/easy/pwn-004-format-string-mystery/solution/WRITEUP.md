# Format String Mystery

## 1. Challenge Overview

`format_string_mystery` adalah ELF64 x86-64 statis non-PIE stripped. `main` membaca input dengan `fgets` lalu memanggil `printf("echo: "); printf(buf);`. Jalur `win` mendekode token dengan seed 64-bit dari blob `PWN004FS`.

## 2. Objective

Menunjukkan kebocoran format string dan memulihkan token dari parameter seed/target untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 statis non-PIE, stripped.
- Muncul string `PWN-004 format string console` dan `format string leak accepted`.
- Panggilan `printf` kedua memakai buffer pengguna sebagai format string.
- Blob `PWN004FS` sepanjang 38 byte berada di `.rodata` dengan seed 8 byte di offset 10.

## 4. Hypothesis

Input seperti `%p.%p.%p` akan membocorkan nilai stack, termasuk data yang dapat dikorelasikan dengan seed. Karena seed juga tersimpan di blob, token dapat direkonstruksi dengan menghasilkan byte kunci dari state yang sama dan melakukan XOR dengan target.

## 5. Analysis

1. Cari string `format string console` di disassembly untuk menemukan `main`.
2. Perhatikan `printf(buf)` yang tidak memakai format literal; ini adalah format string vulnerability.
3. Uji secara statis atau di sandbox terisolasi dengan `%p` untuk melihat nilai yang bocor dari stack.
4. Ekstrak blob `PWN004FS`: length=0x0c, seed=0x1122334455667788 (little-endian), target di offset 18..33, checksum di offset 34..37.
5. Validasi FNV-1a atas 34 byte pertama.
6. Untuk setiap i, hitung `state = (seed + (i+1)*0x9E3779B97F4A7C15) & ((1<<64)-1)`, ambil byte `(state >> (8*(i%8))) & 0xFF`, lalu XOR dengan target[i]. Hasilnya token `fmt_leak_318`.
7. Bungkus token dengan format `LKS{pwn_<token>}`.

## 6. Tools Used

- objdump
- Ghidra
- GDB
- Python

## 7. Solution Explanation

Format string yang dikendalikan pengguna memberi kemampuan membaca argumen variadik dan stack. Verifier tidak mengeksekusi binary; ia memeriksa ELF, blob, dan checksum lalu memakai seed untuk membangkitkan byte kunci yang sama dan mendekode token.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/easy/pwn-004-format-string-mystery/solution/verify.py
```

Verifier hanya mencetak flag bila blob `PWN004FS` utuh dan checksum cocok; perubahan pada seed atau target menggagalkan verifikasi.

## 9. Learning Points

- Gunakan `printf("%s", buf)` atau format literal tetap untuk mencetak input.
- Format string vulnerability dapat menjadi primitive information leak.
- Kebocoran kecil dapat digabungkan dengan data statis untuk merekonstruksi rahasia.
