# Stack of Clues

## 1. Challenge Overview

`stack_assembler` adalah ELF64 statis stripped yang menerima satu argumen. Program menyalin tiga potongan karakter dari blob `REV007ST` ke dalam tiga buffer lokal di stack, lalu memanggil fungsi `assemble_stack` untuk menggabungkannya sebelum membandingkan dengan argumen.

## 2. Objective

Membaca struktur Piece pada stack dan data, merakit token sesuai slot, lalu membentuk flag `LKS{rev_<token>}`.

## 3. Initial Observation

- Dikompilasi dengan frame pointer (`rbp`) sehingga variabel lokal dan argumen fungsi terlihat jelas di stack.
- Blob `REV007ST` diawali count `3`, lalu tiga record 8 byte: field `slot`, padding 3 byte, dan `data[4]`.
- Record di `.rodata` berurutan slot `2`, `0`, `1` dengan data `815`, `fra`, dan `me_`.
- Fungsi perakitan menyalin karakter sampai NUL dari ketiga buffer ke satu buffer lokal lalu membandingkannya dengan input.

## 4. Hypothesis

Urutan penyusunan token ditentukan oleh field `slot`, bukan offset record di blob. Dengan mengurutkan data menurut slot 0, 1, 2 dan mengabaikan byte padding/NUL, token lengkap dapat direkonstruksi.

## 5. Analysis

1. Buka `main` di Ghidra atau `objdump -d -M intel`. Perhatikan pembacaan record dari tabel dan percabangan berdasarkan byte pertama record.
2. Identifikasi tiga buffer 4 byte di stack untuk slot 0, 1, dan 2, serta bagaimana `copy_piece(dst, src)` menyalin empat byte.
3. Amati panggilan ke `assemble_stack` dan konvensi argumen `rdi`, `rsi`, `rdx`, `rcx` untuk tiga string sumber dan satu buffer tujuan.
4. Ekstrak record dari blob `REV007ST` di offset 12: `(slot=2, "815")`, `(slot=0, "fra")`, `(slot=1, "me_")`.
5. Susun menurut slot sehingga menjadi `fra` + `me_` + `815` = `frame_815`.
6. Uji dengan binary lalu susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- GDB
- hex editor
- Python

## 7. Solution Explanation

Token tidak muncul sebagai satu string utuh di binary. Verifier memvalidasi magic dan checksum blob `REV007ST`, membaca tiga record Piece, memetakan datanya ke slot masing-masing, lalu merakit token berdasarkan indeks slot. Urutan fisik record di blob sengaja tidak sama dengan urutan slot.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/medium/rev-007-stack-of-clues/solution/verify.py
```

Verifier mencetak flag dan keluar dengan kode `0` bila struktur blob valid. Jika blob diubah sehingga slot duplikat, slot hilang, atau checksum salah, verifier gagal.

## 9. Learning Points

- Frame pointer memudahkan pemetaan variabel lokal dan argumen di stack.
- Struktur data kecil di `.rodata` sebaiknya dibaca sebagai record, bukan sebagai string mentah.
- Urutan logis tidak selalu sama dengan urutan fisik data di file.
