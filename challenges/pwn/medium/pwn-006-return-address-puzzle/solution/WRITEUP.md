# Return Address Puzzle

## 1. Challenge Overview

`return_address_puzzle` adalah ELF64 x86-64 statis non-PIE stripped tanpa canary. `main` membaca 128 byte ke buffer 32 byte. Fungsi `win` di alamat tetap mendekode token dengan `rotr8(target, rotation) ^ key`.

## 2. Objective

Menghitung offset return address dan memulihkan token dari `PWN006RA` untuk membentuk flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 statis non-PIE, stripped, tanpa canary.
- String `PWN-006 return address reader` dan `return address overwritten` muncul.
- `main` memakai `read(0, buf, 128)` ke buffer 32 byte.
- Blob `PWN006RA` berada di `.rodata` dengan rotation di offset 10.

## 4. Hypothesis

Payload 32 byte buffer + 8 byte saved RBP + alamat `win` akan mengalihkan eksekusi. Token di `win` tidak bergantung pada alamat, sehingga dapat didekode langsung dengan rotasi kanan dan XOR.

## 5. Analysis

1. Cari string `PWN-006 return address reader` dan buka `main` di Ghidra/objdump.
2. Perhatikan buffer 32 byte, ketiadaan canary, serta `read` sepanjang 128 byte.
3. Ukur offset dari awal buffer ke saved return address (buffer + padding + saved RBP) dan tentukan alamat `win`.
4. Ekstrak blob `PWN006RA`: length di offset 8, key di offset 9, rotation di offset 10, target di offset 12..27, checksum di offset 28..31.
5. Validasi checksum FNV-1a 32-bit.
6. Untuk `i < length`, hitung `rotr8(target[i], rotation) ^ key`. Hasilnya token `ret2win_529`.
7. Susun flag dengan format `LKS{pwn_<token>}`.

## 6. Tools Used

- objdump
- Ghidra
- GDB
- readelf
- Python

## 7. Solution Explanation

Return address overwrite memungkinkan lompatan langsung ke fungsi yang tidak dipanggil normal. Verifier statis memeriksa ELF dan checksum, lalu membalik rotasi serta XOR untuk membuktikan token.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/medium/pwn-006-return-address-puzzle/solution/verify.py
```

Verifier mencetak flag dan keluar `0` untuk artefak yang utuh; modifikasi blob atau header ELF ditolak.

## 9. Learning Points

- Saved return address dapat dikendalikan melalui overflow stack.
- Mitigasi canary dan PIE mengubah strategi exploit secara signifikan.
- Pahami perbedaan rotasi kiri dan kanan saat melakukan inversi transformasi.
