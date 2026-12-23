# The Final Reconstruction

## 1. Challenge Overview

`final15_reconstruct` adalah ELF64 statis stripped hasil kompilasi C++ dengan optimisasi `-O2`. Setiap byte input dipetakan melalui S-box nibble yang dipilih state, dirotasi kiri, di-XOR dengan byte state, dan ditambah byte state lainnya. Hasilnya dibandingkan dengan target di blob `REV015FN`.

## 2. Objective

Merekonstruksi seluruh alur transformasi stateful, membaliknya dengan tepat, dan menyusun flag `LKS{rev_<token>}`.

## 3. Initial Observation

- Blob `REV015FN` berisi panjang 18, seed `0x15F1A307`, empat S-box (64 byte total), target 32 byte, dan checksum.
- Setiap S-box adalah permutasi nilai 0..15; pemilihan S-box bergantung pada dua bit atas state `(state >> 24) & 3`.
- Jumlah rotasi diambil dari dua bit `(state >> 16) & 3` ditambah satu, sehingga bernilai 1 sampai 4.
- Dua byte lain dari state dipakai untuk XOR `(state >> 8) & 0xff` dan penambahan `state & 0xff` modulo 256.

## 4. Hypothesis

State LCG tidak bergantung pada input, hanya pada seed dan indeks. Karena itu seluruh parameter transformasi dapat diregenerasi untuk setiap indeks, lalu keempat operasi dibalik dalam urutan terbalik untuk memperoleh karakter asli.

## 5. Analysis

1. Cari xref string `final: accepted`/`final: rejected` di Ghidra. Di `main`, catat pemeriksaan panjang dan loop transformasi.
2. Rekonstruksi helper `apply_selector`/`mix_round`: pilih S-box dari `(state >> 24) & 3`, substitusi nibble, rotasi kiri, XOR, lalu tambah.
3. Konfirmasi dengan GDB atau breakpoint bahwa state diperbarui di awal setiap iterasi: `state = state * 1103515245 + 12345` pada 32-bit.
4. Ekstrak blob `REV015FN`, validasi checksum, parse panjang, seed, empat S-box, dan target. Pastikan setiap S-box adalah permutasi 0..15.
5. Untuk `i` dari 0 sampai `len-1`: majukan state, hitung `sel`, `rot`, `xor`, `add`; ambil `v = (target[i] - add) & 0xff`, XOR dengan `xor`, rotasi ke kanan `rot`, lalu inverse S-box `sel` pada kedua nibble.
6. Hasilnya `reconstruction_307`. Uji dengan binary dan susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- GDB
- readelf
- Python

## 7. Solution Explanation

Verifier memvalidasi magic dan checksum blob, memastikan keempat S-box valid, lalu menjalankan inverse stateful yang sama untuk setiap indeks. Verifier tidak mencari string flag di binary; seluruh token dihitung dari data dan semantik transformasi yang terdapat pada artefak.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/expert/rev-015-the-final-reconstruction/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag untuk artefak asli. Kerusakan blob, S-box tidak valid, atau checksum salah akan menghentikan verifier tanpa mencetak flag.

## 9. Learning Points

- Transformasi yang tampak kompleks dapat dipahami dengan memisahkan state generation dari operasi byte.
- Analisis dinamis membantu memastikan urutan pembaruan state yang mudah salah dibaca di kode teroptimasi.
- Validasi tabel (misalnya S-box harus permutasi) memperkuat verifier dan analisis.
