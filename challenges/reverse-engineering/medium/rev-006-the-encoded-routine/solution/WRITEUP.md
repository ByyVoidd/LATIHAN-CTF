# The Encoded Routine

## 1. Challenge Overview

`routine_engine` adalah ELF64 statis stripped yang menerima satu argumen. Program menerapkan transformasi tiga tahap untuk setiap byte berdasarkan indeksnya, lalu membandingkan hasilnya dengan tabel target di `.rodata`.

## 2. Objective

Memulihkan token dari tabel target dengan membalik rutin transformasi per-indeks, lalu menyusun flag `LKS{rev_<token>}`.

## 3. Initial Observation

- Binary statis stripped dengan pesan `routine: accepted` dan `routine: rejected`.
- Blob `REV006RT` di `.rodata` berisi magic 8 byte, field panjang 1 byte, padding 1 byte, target 32 byte, dan checksum uint32.
- Loop validasi memakai indeks `i` pada penambahan, pemilihan jumlah rotasi, dan mask XOR.
- Tidak ada konstanta tabel S-box; transformasi sepenuhnya aritmetika dan rotasi bit.

## 4. Hypothesis

Karena setiap tahap encoder dapat diinversi dan hanya bergantung pada indeks serta konstanta yang tetap, tabel target dapat didekode secara langsung tanpa brute force.

## 5. Analysis

1. Temukan fungsi validasi lewat string `routine: accepted`/`routine: rejected` di Ghidra atau `objdump -d`.
2. Baca loop `for (i = 0; i < len; i++)`: catat penambahan `17*i + 9`, rotasi kiri `(i % 3) + 1`, dan XOR `0xA7 ^ ((i * 13) & 0xFF)`.
3. Ekstrak blob `REV006RT`, periksa checksum FNV-1a pada 42 byte pertama, lalu ambil `len` dan tabel target.
4. Untuk setiap `i < len`, hitung `v = target[i] ^ (0xA7 ^ ((i * 13) & 0xFF))`.
5. Rotasi `v` ke kanan sejauh `(i % 3) + 1`, lalu kurangi dengan `17*i + 9` modulo 256.
6. Token yang diperoleh adalah `routine_643`. Uji dengan binary lalu susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- hex editor
- Python

## 7. Solution Explanation

Verifier memeriksa magic dan checksum blob `REV006RT`, mengambil panjang token dan 32 byte target, kemudian menjalankan inverse tiga tahap dalam urutan terbalik. Setelah itu token diperiksa terhadap charset yang diizinkan sebelum flag dibentuk dan dicetak.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/medium/rev-006-the-encoded-routine/solution/verify.py
```

Verifier mengembalikan kode `0` untuk artefak asli dan mencetak flag di baris terakhir. Perubahan pada blob atau checksum membuat verifier gagal.

## 9. Learning Points

- Komposisi fungsi dibalik dengan menginversi tahap terakhir lebih dahulu.
- Nilai yang bergantung pada indeks membuat setiap byte memiliki transformasi berbeda.
- Rotasi bit dan aritmetika modulo 256 harus dihitung dengan mask yang tepat di Python.
