# NX Is Watching

## 1. Challenge Overview

`nx_is_watching` adalah ELF64 x86-64 statis non-PIE stripped dengan GNU_STACK non-executable. Overflow pada `main` dapat menimpa return address, tetapi tidak dapat mengeksekusi shellcode stack; jalur `win` akan mendekode blob `PWN008NX`.

## 2. Objective

Menjelaskan strategi ROP di bawah NX dan memulihkan token dari blob untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 statis non-PIE, stripped; GNU_STACK tanpa flag eksekusi.
- String `PWN-008 NX enabled: ret2win needs a ROP chain` dan `NX bypassed with return-oriented chain` ada.
- `main` membaca 128 byte ke buffer 32 byte.
- Blob `PWN008NX` sepanjang 32 byte dengan key di offset 9 dan step di offset 10.

## 4. Hypothesis

NX tidak mencegah overwrite return address; ia hanya mencegah eksekusi data di stack. Rantai ROP dapat memakai gadget yang sudah ada untuk memanggil `win`. Token dipulihkan dengan operasi terbalik dari encoder blob.

## 5. Analysis

1. Periksa GNU_STACK/proteksi NX dan buka `main` di disassembler.
2. Temukan `win` dan gadget yang tersedia di segment kode untuk menyusun rantai ROP.
3. Catat bahwa transformasi token tidak bergantung pada alamat PIE karena binary non-PIE.
4. Ekstrak `PWN008NX`: length di offset 8, key di offset 9, step di offset 10, target di offset 12..27, checksum di offset 28..31.
5. Validasi FNV-1a atas 28 byte pertama.
6. Untuk `i < length`, hitung `v = target[i] ^ ((key + i*step) & 0xFF)`, lalu `rotr8(v, (i % 3) + 1)`. Hasilnya token `nx_rop_193`.
7. Susun flag dengan format `LKS{pwn_<token>}`.

## 6. Tools Used

- checksec
- objdump
- Ghidra
- ROPgadget
- Python

## 7. Solution Explanation

NX mengharuskan penyerang memakai kode yang sudah ada (gadget) untuk membentuk perilaku baru. Verifier memvalidasi ELF dan checksum, lalu menginversi XOR dan rotasi untuk memperoleh token.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/medium/pwn-008-nx-is-watching/solution/verify.py
```

Verifier mengembalikan `0` dan mencetak flag untuk artefak asli; blob atau header yang berubah akan ditolak.

## 9. Learning Points

- NX memblokir eksekusi data di stack atau heap.
- ROP menyusun perilaku dari potongan kode yang sudah ada.
- Periksa mitigasi binary sebelum memilih pendekatan eksploitasi.
