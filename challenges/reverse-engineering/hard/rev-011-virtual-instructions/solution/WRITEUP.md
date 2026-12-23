# Virtual Instructions

## 1. Challenge Overview

`vm11_runner` adalah ELF64 statis stripped yang menerima satu argumen. Fungsi `run_vm` menjalankan bytecode dari blob `REV011VM`; program mencocokkan argumen dengan `out_len` byte pertama memori hasil eksekusi VM.

## 2. Objective

Memetakan opcode VM, mengeksekusi bytecode di emulator atau debugger, lalu menyusun flag `LKS{rev_<token>}` dari output memori.

## 3. Initial Observation

- Blob `REV011VM` berisi header `out_len`, `code_len`, 128 byte area kode, dan checksum FNV-1a.
- Dispatch VM mengenali opcode `0x01` PUSH imm, `0x02` DUP, `0x03` XOR, `0x04` ADD, `0x05` ROTL1, `0x06` STORE addr, `0x07` LOAD addr, `0x08` SWAP, dan `0x09` HALT.
- Setiap karakter dibangun dengan mendorong dua nilai, XOR, mendorong nilai ketiga, ADD modulo 256, lalu menyimpannya ke alamat indeks karakter.
- Tidak ada byte plaintext token yang berurutan di dalam blob; byte operand tersebar di sepanjang bytecode.

## 4. Hypothesis

Dengan memetakan handler `switch` secara akurat dan menjalankan bytecode sampai HALT, isi `mem` dapat direproduksi persis. Hasilnya harus sama dengan input yang membuat binary mencetak `vm: accepted`.

## 5. Analysis

1. Temukan `run_vm` melalui xref string `vm: accepted`/`vm: rejected` atau pola dispatch `switch` di `main`.
2. Catat efek setiap opcode: stack `int`, `sp`, `mem[256]` byte, dan `ip` yang bertambah 1 atau 2 byte untuk operand.
3. Ekstrak blob `REV011VM` dan validasi checksum. Baca `code_len` little-endian di offset 10, lalu ambil `code = blob[12:12+code_len]`.
4. Tulis emulator Python dengan stack dan memori 256 byte; tangani semua opcode termasuk validasi batas.
5. Setelah `0x09` HALT, ambil `mem[:out_len]`. Hasilnya `orbit_729`.
6. Uji `./vm11_runner orbit_729`; program mencetak `vm: accepted`. Susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- GDB
- Python

## 7. Solution Explanation

Verifier tidak menjalankan binary native. Ia membaca blob, memvalidasi checksum, lalu menjalankan emulator bytecode yang sama dengan semantik handler asli. Emulator wajib mencapai HALT dan batas operasi dijaga; output diambil dari `mem[:out_len]` lalu dibentuk menjadi flag.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/hard/rev-011-virtual-instructions/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag untuk blob asli. Magic, ukuran, checksum, opcode, atau stack yang tidak valid membuat verifier gagal.

## 9. Learning Points

- Bytecode kustom dapat dianalisis dengan memetakan `switch` dispatch ke semantik operasi.
- Emulator kecil sering lebih aman dan deterministik daripada menebak input lewat oracle.
- Perbedaan satuan panjang byte versus jumlah instruksi penting saat mengurai header.
