# Multi-Layer Transformation

## 1. Challenge Overview

`layer13_transform` adalah ELF64 statis stripped yang menerima satu argumen. Encoder membentuk setiap byte melalui S-box nibble, rotasi kiri, XOR dengan stream LCG, lalu membalik keseluruhan array sebelum dibandingkan dengan target.

## 2. Objective

Membalik empat lapisan transformasi dengan urutan yang benar, memvalidasi hasilnya, lalu menyusun flag `LKS{rev_<token>}`.

## 3. Initial Observation

- Blob `REV013ML` berisi panjang 10, seed uint32, S-box 16 byte, target 16 byte, dan checksum FNV-1a.
- S-box adalah permutasi dari nilai 0..15 yang dipakai untuk nibble tinggi dan rendah secara terpisah.
- LCG diperbarui sebelum XOR untuk setiap indeks; hanya byte atas `(state >> 24)` yang dipakai.
- Perbandingan akhir dilakukan dengan `target[i] == stage[len - 1 - i]`, menandakan lapisan pembalikan array.

## 4. Hypothesis

Semua lapisan bersifat invertible: S-box dapat diinversi, rotasi dapat dibalik arahnya, XOR dengan stream LCG dapat diulang dengan seed yang sama, dan pembalikan array dapat dibatalkan dengan membaca target dari belakang.

## 5. Analysis

1. Temukan fungsi validasi lewat string `layers: accepted`/`layers: rejected`.
2. Di dalam loop, catat urutan: `sbox[hi] << 4 | sbox[lo]`, `rotl8`, `state = state * 1664525 + 1013904223`, lalu `^= state >> 24`.
3. Catat bahwa loop perbandingan membaca target secara terbalik terhadap indeks stage.
4. Ekstrak blob `REV013ML`, validasi checksum, lalu siapkan inverse S-box dan seed `0x5EED1301`.
5. Untuk `i` dari 0 sampai `len-1`: majukan state, ambil `target[len-1-i]`, XOR dengan byte atas state, rotasi ke kanan `(i%3)+1`, lalu inverse S-box pada kedua nibble.
6. Hasilnya `strata_508`. Uji dengan binary dan susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- Python
- hex editor

## 7. Solution Explanation

Verifier memvalidasi blob, memastikan S-box benar-benar permutasi 0..15, membangun inverse S-box, lalu menjalankan dekode terbalik lapisan demi lapisan. State LCG dimajukan dalam urutan yang sama seperti encoder asli sehingga stream XOR tetap sinkron.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/hard/rev-013-multi-layer-transformation/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag jika blob serta parameter lapisan valid. Perubahan pada S-box, seed, target, atau checksum membuat verifier gagal.

## 9. Learning Points

- Transformasi berlapis dibalik dari lapisan terakhir ke lapisan pertama.
- S-box nibble memerlukan tabel invers yang dibangun dari pemetaan nilai ke indeks.
- Generator state harus dijalankan dengan urutan dan jumlah update yang tepat meskipun data dibaca terbalik.
