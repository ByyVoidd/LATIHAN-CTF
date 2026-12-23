# Memory Management Maze

## 1. Challenge Overview

`memory_management_maze` adalah ELF64 x86-64 statis non-PIE stripped. `main` mengalokasikan dua chunk, membebaskan `a` lalu `b`, menolkan 16 byte pertama chunk `a` melalui pointer lama, kemudian membebaskan `a` sekali lagi untuk membentuk siklus tcache. `win` memakai `heap_base` dari blob `PWN011MM` untuk mendekode token.

## 2. Objective

Menjelaskan double free/tcache poisoning dan memulihkan token dari `PWN011MM` untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 statis non-PIE, stripped.
- String `PWN-011 double free completed` dan `tcache poisoned and reused` ada.
- Sebelum `free(a)` kedua, program memanggil `memset(a, 0, 16)` pada pointer yang sudah dibebaskan.
- Blob `PWN011MM` berukuran 36 byte; heap_base berada di offset 12..15.
- Heap base yang valid pada blob harus kelipatan 0x1000 dan bukan nol.

## 4. Hypothesis

Double free memungkinkan tcache list berisi chunk yang sama lebih dari sekali. Pada glibc modern, pemeriksaan double free tcache memakai field `key`; menimpa field tersebut lewat pointer lama dapat membuat `free(a)` kedua lolos dan membentuk siklus. Safe-linking mengaitkan pointer dengan alamat chunk, sehingga parameter heap_base menjadi bagian derivasi kunci token. Karena heap_base juga tersimpan di blob, token dapat dipulihkan secara statis.

## 5. Analysis

1. Identifikasi ELF dan buka `main`; ikuti panggilan `malloc` dan `free`.
2. Perhatikan `free(a)`, `free(b)`, `memset(a, 0, 16)`, lalu `free(a)` sebagai upaya double free yang membersihkan metadata tcache.
3. Baca `win` dan pahami bagaimana `heap_base >> 12` dipakai bersama indeks untuk membentuk byte kunci.
4. Ekstrak `PWN011MM`: length di offset 8, key di offset 9, heap_base 32-bit di offset 12..15, target di offset 16..31, checksum di offset 32..35.
5. Pastikan heap_base kelipatan 0x1000 dan validasi checksum FNV-1a atas 32 byte pertama.
6. Untuk `i < length`, hitung `target[i] ^ key ^ (((heap_base >> 12) + i*0x1F) & 0xFF)`. Hasilnya token `tcache_715`.
7. Susun flag dengan format `LKS{pwn_<token>}`.

## 6. Tools Used

- objdump
- Ghidra
- GDB
- glibc malloc docs
- Python

## 7. Solution Explanation

Double free dapat merusak daftar free/tcache dan membuka jalan ke alokasi duplikat. Program menimpa metadata tcache lewat pointer yang sudah dibebaskan sebelum free kedua, sehingga siklus tcache dapat terbentuk. Pada glibc modern, safe-linking meng-XOR pointer dengan alamat chunk yang digeser. Verifier memeriksa ELF, alignment heap_base, checksum, lalu mendekode token dengan formula tersebut.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/hard/pwn-011-memory-management-maze/solution/verify.py
```

Verifier hanya mencetak flag jika heap_base valid, checksum cocok, dan ELF memenuhi format.

## 9. Learning Points

- Double free dapat merusak metadata alokator.
- tcache poisoning memanfaatkan daftar chunk yang dibebaskan.
- Safe-linking menambah ketergantungan pada alamat heap, sehingga leak alamat menjadi penting.
