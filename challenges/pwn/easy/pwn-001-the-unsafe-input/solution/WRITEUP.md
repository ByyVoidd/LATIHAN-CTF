# The Unsafe Input

## 1. Challenge Overview

`unsafe_input` adalah ELF64 x86-64 statis non-PIE yang di-strip dan tidak memiliki stack canary. Program membaca input dengan `read(0, frame.buf, 256)` ke buffer 32 byte, sehingga nilai guard di setelah buffer dapat ditimpa. Jalur `win()` memuat token terenkode dalam blob `PWN001UI`.

## 2. Objective

Menentukan overflow yang diperlukan untuk melewati pemeriksaan guard dan memulihkan token dari blob, lalu membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 little-endian x86-64, tipe `EXEC`, statis, tanpa simbol.
- String `PWN-001 unsafe input reader`, `unsafe input accepted`, dan `input stored; guard unchanged` tersedia.
- Terdapat blob unik dengan magic `PWN001UI` di area data baca-saja.
- Verifier juga memvalidasi header ELF dan checksum FNV-1a atas isi blob.

## 4. Hypothesis

Karena panjang input tidak dibatasi, payload lebih dari 32 byte dapat menimpa guard. Jika guard bernilai 0x41424344, eksekusi masuk ke `win()`. Token yang dicetak/didekode `win` dapat direkonstruksi langsung dari blob `PWN001UI`.

## 5. Analysis

1. Jalankan `readelf -h` dan `readelf -S` untuk memastikan ELF64 x86-64 dan menemukan area `.rodata`.
2. Cari string `unsafe input accepted`; ikuti xref menuju fungsi `win` dan `main`.
3. Di `main`, hitung offset buffer 32 byte menuju guard, lalu perhatikan nilai pembanding `0x41424344`.
4. Temukan magic `PWN001UI`: layout-nya adalah 8 byte magic, 1 byte panjang, 1 byte key, 16 byte target, dan checksum 4 byte little-endian.
5. Hitung FNV-1a 32-bit atas 26 byte pertama blob; cocokkan dengan checksum di offset 26.
6. XOR byte target ke-i dengan key untuk `i < length`. Hasilnya token `unsafe_read_481`.
7. Susun flag dengan format `LKS{pwn_<token>}` memakai token tersebut.

## 6. Tools Used

- readelf
- objdump
- Ghidra
- Python
- checksec

## 7. Solution Explanation

Penyebabnya adalah `read` dengan jumlah byte yang jauh melebihi ukuran buffer. Guard tidak cukup menjadi pengaman bila nilainya dapat ditimpa oleh overflow. Verifier tidak menjalankan binary; ia memeriksa ELF, menemukan blob unik, memvalidasi checksum, lalu menginversi XOR untuk membuktikan token.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/easy/pwn-001-the-unsafe-input/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag hanya jika blob dan checksum utuh. Artefak yang diubah akan ditolak.

## 9. Learning Points

- Selalu batasi jumlah byte yang dibaca ke ukuran buffer tujuan.
- Stack overflow klasik dapat mengubah variabel bersebelahan maupun saved return address.
- Jangan menjalankan binary rentan di host; gunakan sandbox terisolasi tanpa jaringan.
