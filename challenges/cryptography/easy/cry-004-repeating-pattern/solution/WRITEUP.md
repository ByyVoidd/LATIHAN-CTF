# Repeating Pattern

## 1. Challenge Overview

`burst.bin` berisi byte biner hasil XOR dengan satu byte key yang diulang. Catatan demodulator memberi known plaintext bahwa pesan ASCII dimulai dengan `LOG:`.

## 2. Objective

Memulihkan byte key dari empat byte pertama ciphertext dan known plaintext, mendekripsi seluruh burst, lalu mengambil tag untuk membentuk flag.

## 3. Initial Observation

- `burst.bin` tidak dapat dibaca sebagai teks langsung.
- Panjang plaintext sama dengan panjang ciphertext.
- Catatan menyebut single-byte XOR dan prefix `LOG:`.

## 4. Hypothesis

Karena XOR bersifat self-inverse, byte key dapat dihitung dari satu posisi: `key = ciphertext[0] XOR ord('L')`. Key yang sama harus menjelaskan seluruh prefix `LOG:` dan menghasilkan teks ASCII yang dapat dibaca pada seluruh burst.

## 5. Analysis

1. Baca `burst.bin` sebagai byte.
2. Hitung `key = ciphertext[0] ^ ord('L')`.
3. Verifikasi bahwa empat byte pertama setelah XOR dengan key menjadi `LOG:`.
4. XOR seluruh byte dengan key yang sama.
5. Pastikan semua byte berada pada rentang ASCII printable.
6. Temukan `tag=noise_4821` di plaintext, ambil nilainya, dan susun flag dengan pola `xor_<tag>`.

## 6. Tools Used

- Python (`bytes`, XOR, `chr`)
- `xxd` atau hex editor
- Text editor

## 7. Solution Explanation

XOR dengan key satu byte sangat lemah karena satu known plaintext byte langsung mengungkap key. Verifier memanfaatkan crib `LOG:` untuk menghitung dan memvalidasi key, lalu mendekripsi seluruh file. Validasi printable ASCII dan pola `tag=` mencegah false positive. Dalam konteks nyata, XOR satu byte tidak boleh dianggap enkripsi modern yang aman; ini adalah latihan konsep operasi XOR.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/easy/cry-004-repeating-pattern/solution/verify.py
```

Verifier harus mencetak flag yang benar dan keluar dengan kode `0`. Jika byte ciphertext diubah, key atau hasil dekripsi tidak lagi valid.

## 9. Learning Points

- XOR adalah operasi yang dapat dibalik dengan operan yang sama.
- Known plaintext dapat langsung membocorkan key pada XOR satu byte.
- Validasi format plaintext penting untuk memastikan hasil dekripsi bukan kebetulan.
