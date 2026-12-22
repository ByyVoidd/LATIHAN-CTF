# The Nonce Reuse

## 1. Challenge Overview

`nonce_case.txt` berisi simulasi stream cipher offline. Dua pesan dienkripsi dengan key dan nonce yang sama sehingga keduanya memakai keystream identik. Plaintext pertama diketahui, sedangkan plaintext kedua memuat token.

## 2. Objective

Memanfaatkan hubungan XOR antara dua ciphertext dan plaintext pertama untuk memulihkan plaintext kedua, lalu mengambil token untuk membentuk flag.

## 3. Initial Observation

- `c1_hex` dan `c2_hex` memiliki panjang yang sama.
- Plaintext pertama diketahui: `TRANSMIT: scheduled maintenance at 0200.`
- Catatan menyebut key dan nonce dipakai ulang untuk kedua pesan.

## 4. Hypothesis

Karena `c1 = p1 XOR ks` dan `c2 = p2 XOR ks`, maka `c1 XOR c2 = p1 XOR p2`. Dengan `p1` yang diketahui, `p2 = c1 XOR c2 XOR p1` tanpa perlu mengetahui key atau nonce.

## 5. Analysis

1. Baca `c1_hex` dan `c2_hex`, ubah keduanya menjadi byte.
2. Pastikan panjang keduanya sama dengan panjang plaintext pertama yang diketahui.
3. Hitung `p2 = c1 XOR c2 XOR p1` per byte.
4. Decode hasil sebagai ASCII. Diperoleh `OVERRIDE: vault token=split_46 is ready.`.
5. Ambil token `split_46` dan susun flag dengan pola `nonce_reuse_<token>`.

## 6. Tools Used

- Python (`bytes.fromhex`, XOR byte)
- Text editor
- Kalkulator XOR (opsional)

## 7. Solution Explanation

Stream cipher menggunakan keystream yang sama dua kali berarti dua ciphertext berbagi mask yang sama. XOR kedua ciphertext saling menghapus keystream dan menyisakan XOR dua plaintext. Nonce yang seharusnya unik mencegah keystream berulang; pengulangan nonce menghancurkan kerahasiaan tanpa perlu memecahkan algoritma stream cipher. Verifier memulihkan plaintext kedua dan memeriksa format `token=... is ready.`.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/medium/cry-009-the-nonce-reuse/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Ciphertext yang diubah atau panjang yang tidak cocok akan langsung ditolak.

## 9. Learning Points

- Nonce harus unik untuk setiap pesan pada stream cipher dengan key yang sama.
- Nonce reuse membocorkan XOR plaintext dan sering kali cukup untuk memulihkan pesan.
- Simulasi ini menunjukkan konsep secara offline, bukan eksploitasi terhadap sistem nyata.
