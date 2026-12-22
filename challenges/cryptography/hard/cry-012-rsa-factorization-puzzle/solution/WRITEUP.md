# RSA Factorization Puzzle

## 1. Challenge Overview

`modulus.txt` berisi modulus RSA besar `n`, public exponent `e = 65537`, dan ciphertext `c`. Dua prima pembentuk `n` sengaja dibuat berdekatan sehingga Fermat factorization dapat digunakan.

## 2. Objective

Menemukan `p` dan `q` dengan Fermat factorization, menghitung private exponent, mendekripsi token ASCII, lalu membentuk flag `fermat_<token>`.

## 3. Initial Observation

- `n` jauh lebih besar daripada challenge RSA kecil sebelumnya.
- Petunjuk menyebut selisih `p` dan `q` kecil.
- Token hasil dekripsi berformat `factor-key-9999`.

## 4. Hypothesis

Jika `p` dan `q` berdekatan, maka `n = ((p+q)/2)^2 - ((p-q)/2)^2`. Mulai dari `a = ceil(sqrt(n))`, nilai `a^2 - n` akan menjadi kuadrat sempurna `b^2` setelah sejumlah kecil iterasi, sehingga `p = a-b` dan `q = a+b`.

## 5. Analysis

1. Baca `n`, `e`, dan `c` dari `modulus.txt`.
2. Mulai dari `a = isqrt(n)` yang dibulatkan ke atas.
3. Hitung `b^2 = a^2 - n`; jika `b = isqrt(b^2)` memenuhi `b^2`, maka faktor ditemukan. Jika tidak, naikkan `a` satu.
4. Diperoleh faktor `p = 1208925819614629175940761` dan `q = 1208925819649813555683949` setelah 128 iterasi.
5. Hitung `phi = (p-1)(q-1)`, `d = pow(e, -1, phi)`, lalu `m = pow(c, d, n)`.
6. Ubah `m` menjadi byte big-endian dan decode ASCII: `factor-key-9307`. Ganti tanda hubung dengan underscore untuk membentuk flag.

## 6. Tools Used

- Python (`math.isqrt`, `pow`)
- Text editor
- Kalkulator big integer (opsional)

## 7. Solution Explanation

RSA menjadi lemah jika dua prima yang dipilih berdekatan karena Fermat factorization tidak bergantung pada besar kecilnya `n` secara langsung, melainkan pada selisih `p-q`. Verifier mengulang algoritme Fermat dengan batas iterasi, memvalidasi hasil kali faktor, lalu mendekripsi dan memeriksa format token. Dalam praktik, prima RSA harus dipilih secara acak dengan ukuran memadai dan jarak yang tidak dapat diprediksi.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/hard/cry-012-rsa-factorization-puzzle/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Modulus yang tidak dapat difaktorkan dalam batas iterasi atau token yang berubah akan ditolak.

## 9. Learning Points

- Fermat factorization efisien ketika `p` dan `q` berdekatan.
- Faktorisasi modulus langsung membongkar RSA karena `phi` dapat dihitung dari `p` dan `q`.
- Pemilihan parameter RSA yang buruk dapat merusak keamanan meskipun ukuran modulus besar.
