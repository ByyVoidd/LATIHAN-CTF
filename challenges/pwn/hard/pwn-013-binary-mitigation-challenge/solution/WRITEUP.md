# Binary Mitigation Challenge

## 1. Challenge Overview

`binary_mitigation` adalah ELF64 x86-64 PIE (`static-pie`) yang di-strip dengan stack protector, NX, dan RELRO penuh. `main` mencetak alamat fungsi, lalu membaca overflow. Blob `PWN013BM` menyimpan canary dan delta PIE yang dipakai bersama untuk token.

## 2. Objective

Menjelaskan profil mitigasi dan memulihkan token dari parameter canary dan PIE untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 tipe `DYN` (PIE), stripped, dengan stack canary dan RELRO penuh.
- String `PWN-013 mitigations: canary, PIE, NX, full RELRO` dan `mitigations bypassed` ada.
- Blob `PWN013BM` sepanjang 48 byte dengan canary di offset 16..23 dan pie_delta di offset 24..27.
- Pemeriksaan verifier mewajibkan canary[0] == 0 dan pie_delta page-aligned.

## 4. Hypothesis

Mitigasi tidak saling menggantikan; masing-masing menambah langkah. Token di blob menggabungkan canary yang bocor dan delta PIE. Dengan mengetahui urutan XOR, token dapat dipulihkan secara statis.

## 5. Analysis

1. Gunakan `checksec`/`readelf` untuk memverifikasi canary, PIE, NX, dan RELRO penuh.
2. Buka `main`; perhatikan alamat fungsi yang dicetak untuk leak PIE dan overflow sesudahnya.
3. Ekstrak `PWN013BM`: length di offset 8, canary di offset 16..23, pie_delta 32-bit di offset 24..27, target di offset 28..43, checksum di offset 44..47.
4. Pastikan canary[0] == 0x00, pie_delta % 0x1000 == 0, dan checksum FNV-1a atas 44 byte pertama cocok.
5. Untuk `i < length`, hitung `target[i] ^ canary[i % 8] ^ ((pie_delta + i) & 0xFF)`. Hasilnya token `mitigate_951`.
6. Susun flag dengan format `LKS{pwn_<token>}`.

## 6. Tools Used

- checksec
- readelf
- objdump
- Ghidra
- GDB
- Python

## 7. Solution Explanation

Canary menghambat overwrite langsung, PIE mengacak alamat, NX menghalangi eksekusi stack, dan RELRO membatasi overwrite GOT. Verifier memeriksa ELF, parameter mitigasi, checksum, lalu menginversi kombinasi XOR canary dan delta PIE.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/hard/pwn-013-binary-mitigation-challenge/solution/verify.py
```

Verifier mencetak flag dan keluar `0` hanya jika canary, delta PIE, checksum, dan header ELF lolos.

## 9. Learning Points

- Mitigasi dapat dikombinasikan untuk memperkecil permukaan eksploitasi.
- Leak tetap dapat melemahkan PIE dan canary bila ada bug informasi.
- Pemeriksaan byte canary nol dan alignment delta adalah validasi penting.
