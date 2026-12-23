# Follow the Branch

## 1. Challenge Overview

`branch_path` adalah ELF64 statis stripped yang menerima satu argumen. Alur utamanya memeriksa panjang lebih dulu, kemudian byte pada indeks tertentu, dan akhirnya seluruh byte. Setiap kegagalan memiliki pesan sendiri.

## 2. Objective

Mengikuti percabangan sampai menemukan tabel pembanding, memulihkan token, lalu membentuk flag `LKS{rev_<token>}`.

## 3. Initial Observation

- Terdapat pesan `branch: missing input`, `branch: length gate failed`, `branch: prefix gate failed`, `branch: suffix gate failed`, `branch: middle gate failed`, dan `branch: final gate failed`.
- Pemeriksaan awal membandingkan indeks ke-0, indeks terakhir, dan indeks ke-6 sebelum loop penuh.
- `.rodata` memuat blob `REV003BR` dengan panjang, kunci XOR, tabel 24 byte, dan checksum FNV-1a.

## 4. Hypothesis

Semua gerbang membaca byte dari hasil dekode tabel yang sama. Karena itu, mengikuti salah satu referensi tabel di disassembly lalu men-decode seluruh tabel akan mengungkap token tanpa harus menebak satu per satu.

## 5. Analysis

1. Catat pesan-pesan kegagalan dengan `strings` dan cari xref-nya di Ghidra atau `objdump -d`.
2. Temukan fungsi utama melalui string `branch: missing input` atau pesan `accepted`.
3. Identifikasi loop yang menghitung `expected[i] = encoded[i] ^ xor_key` dari blob `REV003BR`.
4. Validasi checksum blob, kemudian decode seluruh tabel. Panjang token adalah 10 byte.
5. Cocokkan dengan cabang-cabang yang terlihat: byte pertama, byte terakhir, dan byte indeks 6 semuanya harus sama dengan hasil dekode.
6. Token yang diperoleh adalah `branch_590`; uji dengan binary dan susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- GNU strings
- Python
- GDB

## 7. Solution Explanation

Pemeriksaan bertahap hanya mempersempit kemungkinan dan memberi petunjuk tentang indeks byte yang penting. Semua cabang merujuk data terdekode yang sama. Verifier mencari blob `REV003BR`, memeriksa checksum, lalu melakukan XOR dengan kunci tunggal untuk mendapatkan token. Tidak ada pencarian string flag di dalam verifier.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/easy/rev-003-follow-the-branch/solution/verify.py
```

Verifier mengembalikan kode `0` dan mencetak flag hanya jika blob dan checksumnya utuh.

## 9. Learning Points

- Percabangan parsial dapat menjadi peta menuju data pembanding utama.
- Pesan kegagalan yang berbeda adalah petunjuk control flow yang sering diabaikan.
- Selalu verifikasi token hasil rekonstruksi dengan menjalankan binary atau memeriksa ulang cabang.
