# RSA Public Clue

## 1. Challenge Overview

`rsa_case.txt` memberikan modulus RSA kecil `n`, public exponent `e = 65537`, dan ciphertext `c`. Karena `n` dibangkitkan dari dua prima kecil, modulus dapat difaktorkan dengan trial division.

## 2. Objective

Memfaktorkan `n`, menghitung `phi` dan private exponent `d`, mendekripsi `c` menjadi integer enam digit, lalu membentuk flag `rsa_clue_<m>`.

## 3. Initial Observation

- `n = 2001290189` hanya sekitar 31 bit.
- `e = 65537` dan `c = 516221790`.
- Petunjuk menyebut dua prima kecil untuk pembelajaran.

## 4. Hypothesis

Trial division sampai akar kuadrat `n` akan menemukan faktor prima. Setelah `p` dan `q` diketahui, `phi = (p-1)(q-1)` dan `d = e^-1 mod phi`, sehingga `m = c^d mod n`.

## 5. Analysis

1. Faktorkan `n = 2001290189` dengan trial division. Diperoleh `p = 40009` dan `q = 50021`.
2. Hitung `phi = (40009-1)(50021-1)`.
3. Hitung `d = pow(65537, -1, phi)`.
4. Dekripsi `m = pow(c, d, n)` dan dapatkan `482917`.
5. Validasi dengan `pow(m, e, n) == c`.
6. Susun flag dengan pola `rsa_clue_<m>`.

## 6. Tools Used

- Python (`pow`, loop faktorisasi)
- Kalkulator
- Text editor

## 7. Solution Explanation

Keamanan RSA bergantung pada sulitnya memfaktorkan modulus semiprima besar. Pada challenge ini modulus sengaja dibuat kecil agar peserta dapat melihat langsung hubungan `n`, `phi`, `d`, dan `m`. Verifier melakukan faktorisasi, dekripsi, validasi re-enkripsi, dan memastikan `m` berada pada rentang enam digit. Parameter ini tidak boleh digunakan untuk keamanan nyata.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/medium/cry-008-rsa-public-clue/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Modulus yang tidak dapat difaktorkan dalam batas wajar atau ciphertext yang berubah akan menghasilkan error.

## 9. Learning Points

- RSA menggunakan hubungan `n = p*q`, `phi = (p-1)(q-1)`, dan `e*d ≡ 1 mod phi`.
- Modulus kecil atau prima yang lemah membuat RSA dapat dipatahkan.
- Selalu validasi hasil dekripsi dengan re-enkripsi sebelum menyimpulkan jawaban.
