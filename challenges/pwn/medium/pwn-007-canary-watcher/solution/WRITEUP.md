# Canary Watcher

## 1. Challenge Overview

`canary_watcher` adalah ELF64 x86-64 statis non-PIE, stripped, dikompilasi dengan `-fstack-protector-all`. Blob `PWN007CW` memuat salinan canary 8 byte pada offset 16 dan target pada offset 24.

## 2. Objective

Memahami kombinasi canary dan format string leak, lalu memulihkan token dari blob `PWN007CW` untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 statis non-PIE, stripped; terdapat stack canary.
- String `PWN-007 canary watcher console` dan `canary preserved and reused` ditemukan.
- `main` memiliki panggilan `printf(buf)` dan pembacaan overflow setelahnya.
- Blob `PWN007CW` berukuran 44 byte dengan canary 8 byte di offset 16..23.

## 4. Hypothesis

Format string dapat membocorkan canary. Blob menyimpan canary yang sama, dan token dihasilkan dengan meng-XOR target dengan byte canary yang berulang. Mempertahankan canary saat overflow membuat jalur `win` dapat dicapai.

## 5. Analysis

1. Jalankan `checksec` atau baca metadata untuk melihat stack canary.
2. Cari string console dan `win`; perhatikan `printf(buf)` pada `main` sebagai sumber leak.
3. Pahami bahwa byte pertama canary bernilai 0x00, dan delapan byte canary juga disimpan di blob.
4. Ekstrak `PWN007CW`: length di offset 8, canary di offset 16..23, target di offset 24..39, checksum di offset 40..43.
5. Pastikan canary[0] == 0x00 dan checksum FNV-1a atas 40 byte pertama cocok.
6. Hitung `target[i] ^ canary[i % 8]` untuk `i < length`. Token yang diperoleh adalah `canary_836`.
7. Susun flag dengan format `LKS{pwn_<token>}`.

## 6. Tools Used

- objdump
- Ghidra
- GDB
- checksec
- Python

## 7. Solution Explanation

Canary mendeteksi perubahan nilai sebelum fungsi kembali. Namun format string yang membocorkan canary memungkinkan penyerang menyalin nilai yang benar ke payload. Verifier statis memeriksa ELF, canary minimum, checksum, lalu mendekode token.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/medium/pwn-007-canary-watcher/solution/verify.py
```

Verifier hanya mencetak flag bila canary blob valid (byte pertama nol), checksum cocok, dan header ELF benar.

## 9. Learning Points

- Stack canary adalah nilai acak yang diperiksa sebelum fungsi kembali.
- Kebocoran memori dapat membatalkan manfaat mitigasi.
- Jangan pernah memakai input pengguna sebagai format string.
