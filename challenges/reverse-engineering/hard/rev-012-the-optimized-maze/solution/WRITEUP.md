# The Optimized Maze

## 1. Challenge Overview

`maze12_optimized` adalah ELF64 PIE dinamis yang dibangun dengan Rust dan dioptimalkan. Setelah memeriksa argumen dan panjang input, program memperbarui state xorshift64 untuk setiap indeks dan membandingkan byte input dengan byte target yang di-XOR dengan low byte state.

## 2. Objective

Merekonstruksi loop xorshift dan blob target, lalu membentuk flag `LKS{rev_<token>}` dari token yang diterima binary.

## 3. Initial Observation

- File adalah PIE x86-64 yang dinamis, stripped, dan mengandung runtime Rust.
- String `maze: access granted` dan `maze: access denied` masih tersedia di binary.
- Blob `REV012MZ` menyimpan panjang 8, seed `0x9E3779B97F4A7C15`, target 16 byte, dan checksum FNV-1a.
- Tidak ada simbol fungsi; entry point harus ditelusuri sampai `main` atau gunakan xref string untuk menemukannya.

## 4. Hypothesis

Walaupun optimizer dapat mengubah bentuk loop, transformasi xorshift tetap deterministik. Dengan mengekstrak seed dan target dari blob, token dapat dihitung langsung dengan mengulang pembaruan state yang sama.

## 5. Analysis

1. Jalankan `strings maze12_optimized | grep maze` untuk menemukan pesan sukses/gagal, lalu cari xref di Ghidra.
2. Identifikasi loop yang membaca byte input dan membandingkannya dengan target hasil XOR. Catat tiga konstanta shift `13`, `7`, `17`.
3. Ekstrak blob `REV012MZ` di `.rodata`. Validasi checksum FNV-1a, lalu parse `len=8`, `seed`, dan 16 byte target dengan little-endian.
4. Simulasikan state 64-bit: `state ^= state << 13; state ^= state >> 7; state ^= state << 17`, dengan wrap 64-bit setiap langkah.
5. Byte token ke-i adalah `target[i] ^ (state & 0xff)`. Hasilnya `maze_941`.
6. Uji dengan binary (mis. di WSL Ubuntu) lalu susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- readelf
- GDB
- Python

## 7. Solution Explanation

Verifier memvalidasi magic dan checksum blob `REV012MZ`, mengambil panjang, seed, serta target, lalu menirukan xorshift64 dengan mask 64-bit. Setiap langkah menggunakan low byte state untuk XOR dengan target. Karena seed dan target berasal dari artefak, verifier tidak bergantung pada konstanta token yang ditulis literal.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/hard/rev-012-the-optimized-maze/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag hanya untuk blob yang utuh. Data yang diubah biasanya merusak checksum atau menghasilkan token yang tidak lagi cocok dengan charset.

## 9. Learning Points

- Optimisasi dan LTO mengubah bentuk kode, tetapi konstanta dan alur data utama tetap dapat dikenali.
- Binary Rust dapat dianalisis dengan xref string dan pemahaman runtime dasarnya.
- Simulasi state machine dengan lebar bit yang tepat penting untuk menghindari kesalahan carry.
