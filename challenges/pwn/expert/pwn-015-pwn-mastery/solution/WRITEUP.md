# Pwn Mastery

## 1. Challenge Overview

`pwn_mastery` adalah ELF64 x86-64 PIE (`static-pie`) stripped dengan stack protector, NX, dan RELRO penuh. `main` mencetak alamat fungsi sebagai leak, lalu membaca overflow. `win` memakai LCG, canary, rotasi, pengurangan seed, dan XOR untuk mendekode token.

## 2. Objective

Menjelaskan rantai eksploitasi multi-tahap dan memulihkan token dari `PWN015PM` untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 tipe `DYN` (PIE), stripped, stack canary aktif, NX, dan RELRO penuh.
- String `PWN-015` dan `multi-stage exploitation complete` tersedia.
- Blob `PWN015PM` sepanjang 44 byte: seed di offset 9, canary di offset 12..19, state awal di offset 20..23, target di offset 24..39.
- Verifier mewajibkan byte pertama canary 0x00 dan state awal bukan nol.

## 4. Hypothesis

Token dilindungi oleh lapisan operasi yang harus dibalik dari operasi terakhir ke pertama. State LCG diperbarui sebelum setiap byte, sehingga rotasi dan XOR bergantung pada state yang sama di encoder dan decoder.

## 5. Analysis

1. Jalankan `checksec`/`readelf` untuk memastikan PIE, canary, NX, dan RELRO penuh.
2. Buka `main`, catat leak alamat `win` dan overflow yang tersedia.
3. Baca `win` dan tuliskan urutan transformasi per byte: update state LCG, kurangi `(seed + 7*i)`, XOR canary, rotasi kanan, lalu XOR byte tinggi state.
4. Ekstrak `PWN015PM`: length di offset 8, seed di offset 9, canary di offset 12..19, state 32-bit di offset 20..23, target di offset 24..39, checksum di offset 40..43.
5. Pastikan canary[0] == 0x00, state != 0, dan validasi checksum FNV-1a atas 40 byte pertama.
6. Jalankan loop dekode: `state = (state*1103515245 + 12345) & 0xFFFFFFFF`; `v = (target[i] - ((seed + i*7) & 0xFF)) & 0xFF`; `v ^= canary[i%8]`; `v = rotr8(v, ((state>>16)%3)+1)`; `v ^= (state>>24) & 0xFF`. Hasilnya token `mastery_827`.
7. Susun flag dengan format `LKS{pwn_<token>}`.

## 6. Tools Used

- checksec
- readelf
- objdump
- Ghidra
- GDB
- Python

## 7. Solution Explanation

Tantangan penutup ini menuntut pemahaman menyeluruh: mitigasi tidak menghilangkan kebutuhan akan leak dan urutan transformasi yang benar. Verifier memeriksa ELF, parameter mitigasi, checksum, lalu menginversi transformasi multi-tahap secara deterministik.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/expert/pwn-015-pwn-mastery/solution/verify.py
```

Verifier mencetak flag dan keluar `0` hanya jika canary, state, checksum, dan ELF valid; artefak yang diubah akan ditolak.

## 9. Learning Points

- Rantai eksploitasi nyata sering menggabungkan leak, canary, PIE, dan ROP.
- Transformasi berlapis harus diinversi dengan urutan terbalik.
- Validasi checksum dan parameter mencegah artefak rusak dianggap sah.
