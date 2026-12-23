# Byte by Byte

## 1. Challenge Overview

`byte_transform` adalah ELF64 statis stripped yang menerima satu argumen. Program mengambil setiap byte input, menerapkan XOR dengan kunci byte, menambahkan konstanta, lalu membandingkannya dengan tabel target.

## 2. Objective

Memulihkan token asli dari tabel target dengan membalik transformasi byte, lalu menyusun flag `LKS{rev_<token>}`.

## 3. Initial Observation

- ELF64 statis stripped; pesan hasil berupa `bytes: rejected` dan `bytes: accepted`.
- Blob `REV004BY` berisi panjang token, `xor_key`, `add_key`, padding, 16 byte target, dan checksum.
- Loop perbandingan hanya menerima input yang panjangnya sama dengan field panjang.
- Tidak ada tabel S-box atau operasi per-indeks; transformasi berlaku sama untuk setiap byte.

## 4. Hypothesis

Transformasi bersifat per-byte dan dapat diinversi. Jika encoder melakukan `v = (input ^ xor_key) + add_key`, maka decoder harus melakukan `input = (target - add_key) ^ xor_key` modulo 256.

## 5. Analysis

1. Temukan string `bytes: accepted`/`bytes: rejected`, lalu buka fungsi yang merujuknya.
2. Baca loop `unsigned char value = argv[1][i] ^ BLOB.xor_key; value = value + BLOB.add_key;` dan bandingkan dengan `BLOB.target[i]`.
3. Ekstrak blob `REV004BY`: panjang token 9, `xor_key = 0x5C`, `add_key = 3`, dan 16 byte target.
4. Hitung FNV-1a atas 28 byte pertama blob untuk memastikan checksum di offset 28 cocok.
5. Untuk setiap byte target sampai panjang token, hitung `((target[i] - 3) & 0xFF) ^ 0x5C`.
6. Hasilnya `noise_731`. Uji dengan binary lalu susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- hex editor
- Python

## 7. Solution Explanation

Verifier memvalidasi magic dan checksum blob `REV004BY`, mengambil panjang serta dua konstanta, lalu membalik transformasi byte dengan urutan yang benar. Token yang dihasilkan harus lolos regex charset sebelum flag dicetak.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/easy/rev-004-byte-by-byte/solution/verify.py
```

Verifier mencetak flag dan keluar dengan kode `0` untuk artefak asli; artefak yang diubah akan menggagalkan pemeriksaan magic, ukuran, atau checksum.

## 9. Learning Points

- Urutan operasi pada transformasi byte harus dibalik secara tepat saat melakukan inversi.
- Konstanta kecil di assembly sering merupakan kunci transformasi utama.
- Checksum data memudahkan deteksi artefak yang rusak atau termodifikasi.
