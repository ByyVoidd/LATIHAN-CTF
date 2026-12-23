# Integer Confusion

## 1. Challenge Overview

`integer_confusion` adalah ELF64 x86-64 statis non-PIE. Panjang dari `atoi(argv[1])` disimpan sebagai `int`, diperiksa hanya terhadap batas atas 32, lalu dipakai pada operasi memori dengan konversi ke `size_t`.

## 2. Objective

Menjelaskan jalur integer confusion dan memulihkan token dari `PWN003IC` untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 statis non-PIE, stripped.
- String `PWN-003 signed length reader`, `negative length passed signed check`, dan `length rejected` terlihat.
- Blob `PWN003IC` memiliki layout tetap: magic, length, key, target 16 byte, checksum.
- Program memakai `atoi` dan membandingkan hasilnya dengan 32.

## 4. Hypothesis

Nilai negatif seperti -1 lolos karena `-1 > 32` salah. Ketika nilai itu dipakai sebagai `size_t`, hasilnya menjadi ukuran sangat besar yang memicu overflow. Token tetap dapat dipulihkan dari blob dengan menginversi transformasi `(target + key + 7*i)`.

## 5. Analysis

1. Jalankan `readelf -h` dan buka fungsi `main` di Ghidra atau `objdump -d`.
2. Temukan pemanggilan `atoi`, lalu bandingkan hasilnya hanya dengan `32`.
3. Perhatikan pemakaian nilai tersebut sebagai argumen panjang `read`/memori yang bertipe unsigned.
4. Ekstrak blob `PWN003IC`: length di offset 8, key di offset 9, target di offset 10..25, checksum di offset 26..29.
5. Check checksum FNV-1a 32-bit atas 26 byte pertama.
6. Hitung `(target[i] + key + i*7) & 0xFF` untuk `i < length`; token yang diperoleh adalah `signed_604`.
7. Susun flag dengan pola `LKS{pwn_<token>}`.

## 6. Tools Used

- objdump
- Ghidra
- readelf
- Python

## 7. Solution Explanation

Integer confusion muncul karena nilai negatif tidak dianggap lebih besar dari batas atas. Konversi ke tipe unsigned mengubah nilai itu menjadi panjang besar. Verifier tidak mengandalkan eksekusi; ia memeriksa struktur ELF, checksum, dan menginversi transformasi token.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/easy/pwn-003-integer-confusion/solution/verify.py
```

Verifier mengembalikan `0` dan mencetak flag bila blob valid; artefak yang dirusak akan menghasilkan exit bukan nol.

## 9. Learning Points

- Periksa batas bawah dan batas atas saat memvalidasi panjang.
- Hindari mencampur signed dan unsigned tanpa konversi yang diperiksa.
- Gunakan tipe `size_t` secara konsisten dan tolak nilai negatif lebih awal.
