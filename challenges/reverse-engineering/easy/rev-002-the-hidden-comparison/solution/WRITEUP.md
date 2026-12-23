# The Hidden Comparison

## 1. Challenge Overview

`compare_gate` adalah ELF64 statis dan stripped yang mengambil satu argumen. Jika jumlah karakter sama dengan panjang yang diharapkan dan setiap byte cocok dengan hasil dekode tabel internal, program mencetak `accepted`; selain itu `rejected`.

## 2. Objective

Memulihkan token yang diharapkan oleh jalur perbandingan, memverifikasi integritas blob, lalu menyusun flag `LKS{rev_<token>}`.

## 3. Initial Observation

- ELF64 EXEC, statis, tanpa simbol dan tanpa debug info.
- String `accepted` dan `rejected` menjadi jangkar yang baik untuk menemukan fungsi validasi.
- Di `.rodata` terdapat blob dengan magic `REV002CM`.
- Program menolak argumen yang panjangnya salah sebelum masuk ke loop perbandingan.

## 4. Hypothesis

Blob `REV002CM` menyimpan token dalam bentuk ter-XOR. Loop validasi akan mendekode byte tabel dengan kunci tunggal lalu membandingkannya dengan argumen pengguna, sehingga inversi XOR yang sama akan memulihkan token.

## 5. Analysis

1. Cari referensi ke string `accepted` di Ghidra atau dengan `objdump -d` dan `grep` agar menemukan fungsi validasi.
2. Perhatikan pemeriksaan panjang memakai field `len` pada blob dan loop yang melakukan `tabel[i] ^ key`.
3. Temukan magic `REV002CM` di `.rodata`; baca field `len` (1 byte), `xor_key` (1 byte), 24 byte tabel, lalu checksum uint32 little-endian.
4. Hitung FNV-1a 32-bit atas 34 byte pertama blob dan bandingkan dengan checksum di offset 34. Nilai checksum harus cocok.
5. XOR byte tabel ke-i dengan `xor_key` untuk `i < len`. Hasilnya adalah token `riverstone_419`.
6. Uji dengan `./compare_gate riverstone_419`; program mencetak `accepted`. Susun flag dengan format `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- hex editor
- Python
- GDB

## 7. Solution Explanation

Validasi tidak menyimpan plaintext di memori secara permanen; ia mendekode byte tabel saat runtime. Verifier membaca blob dari artefak, memeriksa magic dan checksum FNV-1a, lalu melakukan XOR yang sama untuk semua byte sampai panjang token. Output akhirnya dibentuk dari token yang valid dan charset-nya diperiksa ketat.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/easy/rev-002-the-hidden-comparison/solution/verify.py
```

Verifier mencetak flag dan keluar dengan kode `0`; checksum atau magic yang rusak membuat verifier gagal sebelum flag sempat dicetak.

## 9. Learning Points

- Obfuscation XOR sederhana tidak menambah kekuatan kriptografis, tetapi tetap harus dikenali urutannya.
- Memeriksa checksum membantu membedakan data asli dari artefak yang terpotong atau termodifikasi.
- Menjalankan binary dengan kandidat token adalah validasi tambahan yang baik setelah analisis statis.
