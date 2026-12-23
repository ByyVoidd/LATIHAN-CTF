# ROP Concept Lab

## 1. Challenge Overview

`rop_concept_lab` adalah ELF64 x86-64 statis non-PIE stripped. `main` membaca overflow ke buffer 32 byte. `win` mendekode token dari blob `PWN012RC`; gadget 16-bit di blob adalah 0x121A dan dipakai untuk membentuk byte kunci serta rotasi.

## 2. Objective

Memahami konsep rantai ROP dan memulihkan token dari `PWN012RC` untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 statis non-PIE, stripped.
- String `PWN-012 ROP concept: pop rdi ; ret` dan `ROP buffer ready` muncul.
- Blob `PWN012RC` berukuran 36 byte; gadget 16-bit berada di offset 10..11.
- Transformasi token memakai rotasi ke kanan dengan periode tiga indeks.

## 4. Hypothesis

Rantai ROP dapat menyiapkan argumen dan memanggil `win`. Parameter gadget di blob tidak hanya menjadi offset; ia juga menjadi bagian byte kunci dan nilai high-byte XOR. Inversi harus membalik urutan XOR, rotasi, dan XOR high-byte.

## 5. Analysis

1. Buka `main` dan perhatikan overflow; cari gadget `pop rdi; ret` atau offset yang dirujuk di `win`.
2. Pahami bahwa pola `pop rdi; ret; arg; win` adalah rantai ROP minimal untuk fungsi satu argumen.
3. Ekstrak `PWN012RC`: length di offset 8, key di offset 9, gadget 16-bit di offset 10..11, target di offset 16..31, checksum di offset 32..35.
4. Validasi FNV-1a atas 32 byte pertama dan pastikan gadget bukan nol.
5. Untuk `i < length`: `v = target[i] ^ key ^ ((gadget + i*8) & 0xFF)`; `v = rotr8(v, (i % 3) + 1)`; hasilkan `v ^ ((gadget >> 8) & 0xFF)`.
6. Token yang diperoleh adalah `rop_chain_284`. Susun flag dengan format `LKS{pwn_<token>}`.

## 6. Tools Used

- objdump
- Ghidra
- ROPgadget
- GDB
- Python

## 7. Solution Explanation

ROP memanfaatkan urutan instruksi pendek yang diakhiri `ret` untuk menyusun perilaku kompleks tanpa mengeksekusi data. Verifier statis memeriksa ELF, blob, checksum, dan menginversi transformasi dengan urutan yang benar.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/hard/pwn-012-rop-concept-lab/solution/verify.py
```

Verifier keluar `0` dan mencetak flag hanya jika blob utuh, gadget valid, dan checksum cocok.

## 9. Learning Points

- Gadget `pop rdi; ret` mengisi register argumen pertama sebelum memanggil fungsi.
- Urutan operasi XOR dan rotasi tidak komutatif; inversi harus membalik urutannya.
- ROP tetap bekerja saat stack tidak dapat dieksekusi.
