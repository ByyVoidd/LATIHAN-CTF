# The Broken Interpreter

## 1. Challenge Overview

`interp14_broken` adalah ELF64 statis stripped yang menerima satu argumen. Interpreter memiliki 8 register byte, memori 256 byte, `ip` dalam satuan instruksi, dan flag `zero`. Bytecode disimpan dalam blob `REV014IN` setelah header.

## 2. Objective

Memetakan instruction set interpreter, menangani handler rotasi yang berperilaku terbalik, lalu membentuk flag `LKS{rev_<token>}` dari memori hasil eksekusi.

## 3. Initial Observation

- Blob `REV014IN` berisi `out_len`, jumlah instruksi, padding, area kode 256 byte, dan checksum.
- Setiap instruksi tepat 4 byte: opcode, operand `a`, operand `b`, dan byte yang tidak dipakai.
- Opcode yang dikenali: `0x01` MOVI, `0x02` XOR, `0x03` ADD, `0x04` ROT, `0x05` STORE, `0x06` LOAD, `0x07` JNZ, `0x08` CMPEQ, `0x09` JZ, `0x0a` JMP, `0x0b` HALT, `0x0c` NOP.
- `main` membandingkan argumen dengan `out_len` byte pertama memori setelah `run_vm` selesai.

## 4. Hypothesis

Encoder membentuk nilai `y = rotl8(ch, rot) ^ mask`, lalu bytecode melakukan XOR dengan mask dan memanggil handler ROT. Karena handler ROT di binary merotasi ke kanan sejauh `rot`, hasil akhirnya kembali menjadi karakter asli. Emulasi handler aktual akan mengungkap token.

## 5. Analysis

1. Temukan `run_vm` melalui xref string `interpreter: accepted`/`interpreter: rejected`.
2. Catat pemetaan opcode dan pastikan operand `a` dan `b` di-mask dengan benar: register `a & 7`, shift `b & 7`.
3. Perhatikan handler `0x04` melakukan `v = (v >> k) | (v << (8 - k))` untuk `k != 0`, yaitu rotasi ke kanan.
4. Ekstrak blob `REV014IN`, validasi checksum, baca `out_len` dan `code_len`, lalu ambil area kode.
5. Emulasikan semua instruksi mulai `ip=0`; `JNZ r7, 3` melewati satu instruksi decoy di indeks 2, lalu setiap karakter menjalankan lima instruksi sampai `HALT`.
6. Baca `mem[:out_len]`; hasilnya `interp_637`. Uji dengan binary dan susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- GDB
- Python

## 7. Solution Explanation

Verifier membaca blob, memvalidasi checksum, lalu menjalankan interpreter Python dengan semantik yang sama persis dengan dispatch di binary, termasuk rotasi ke kanan. Eksekusi harus mencapai HALT. Verifier mengambil `mem[:out_len]`, memeriksa charset, dan membentuk flag.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/expert/rev-014-the-broken-interpreter/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag hanya jika blob utuh dan eksekusi interpreter berhenti normal. Opcode tidak dikenal atau checksum salah membuat verifier gagal.

## 9. Learning Points

- Semantik aktual handler lebih penting daripada asumsi dari nama atau maksud encoder.
- Instruksi decoy dapat dilewati dengan mengikuti alur lompatan secara akurat.
- Interpreter register sederhana dapat diemulasikan penuh dalam beberapa puluh baris Python.
