# The Unexpected Function

## 1. Challenge Overview

`unexpected_module` adalah ELF64 statis yang dikompilasi dari C++ dan tidak di-strip. Tabel simbol memperlihatkan fungsi `decoy_shift`, `decoy_fold`, dan `unexpected_gate`. Program utama memanggil decoy untuk efek samping, tetapi keputusan accepted/rejected ditentukan oleh `unexpected_gate`.

## 2. Objective

Menemukan fungsi pemeriksa sebenarnya, membalik transformasinya, lalu menyusun flag `LKS{rev_<token>}`.

## 3. Initial Observation

- File berstatus `not stripped` sehingga `nm -C` menampilkan simbol fungsi C++.
- String `module: accepted` dan `module: rejected` muncul di dekat pemanggilan `unexpected_gate`.
- Blob `REV005UF` di `.rodata` memuat panjang, `xor_key`, `rotation`, padding, 16 byte target, dan checksum.
- Dua fungsi decoy tidak menerima pointer string input dan tidak dibandingkan dengan hasil akhir.

## 4. Hypothesis

Encoder membentuk `target[i] = rotl8(input[i] ^ xor_key, rotation)`. Maka token dapat dipulihkan dengan `rotr8(target[i], rotation) ^ xor_key` untuk setiap byte sampai panjang token.

## 5. Analysis

1. Jalankan `nm -C unexpected_module | grep -E 'unexpected_gate|decoy|main'` untuk melihat simbol.
2. Buka `main` di Ghidra atau `objdump -d -C`; pastikan hasil `unexpected_gate(argv[1])` mengendalikan pesan `module: accepted`.
3. Di `unexpected_gate`, catat panjang yang diharapkan dan loop yang memanggil helper rotasi lalu XOR.
4. Ekstrak blob `REV005UF`: panjang 10, `xor_key = 0x3D`, `rotation = 1`, dan target 16 byte. Cocokkan checksum FNV-1a.
5. Untuk setiap byte target, rotasi ke kanan sejauh 1 lalu XOR dengan `0x3D`.
6. Token yang diperoleh adalah `signal_286`; uji dengan binary dan susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- nm
- objdump
- Ghidra
- GNU strings
- Python

## 7. Solution Explanation

Verifier memastikan simbol `unexpected_gate` ada di artefak, menemukan blob `REV005UF`, memeriksa checksum, lalu membalik rotasi kiri menjadi rotasi kanan dan melakukan XOR dengan kunci. Decoy tidak digunakan sama sekali oleh verifier.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/easy/rev-005-the-unexpected-function/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag untuk artefak asli. Jika file diubah sehingga simbol atau blob tidak lagi valid, verifier gagal tanpa mencetak flag.

## 9. Learning Points

- Simbol yang tersisa dapat langsung menunjukkan fungsi penting, tetapi tetap perlu dikonfirmasi lewat xref dan alur pemanggilan.
- Fungsi decoy sengaja dibuat terlihat aktif agar analis tidak berhenti pada nama fungsi pertama.
- Rotasi bit bukan operasi simetris terhadap arah; decoder harus memakai arah rotasi yang berlawanan.
