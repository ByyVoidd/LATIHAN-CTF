# The Compiler's Fingerprint

## 1. Challenge Overview

`compiler_print` adalah ELF64 statis dari C++ dengan optimisasi `-O2` dan tidak di-strip. Program menghasilkan kunci 32-bit dari `__VERSION__` memakai FNV-1a, lalu mendekode tabel target dan membandingkannya dengan argumen.

## 2. Objective

Membaca sidik compiler dari artefak, menghitung kunci FNV-1a yang sesuai, memulihkan token, dan menyusun flag `LKS{rev_<token>}`.

## 3. Initial Observation

- Simbol `compiler_signature` dan fungsi `fnv1a` terlihat di `nm -C`.
- `readelf -p .comment` menampilkan `GCC: (Ubuntu 15.2.0-16ubuntu1) 15.2.0`.
- Blob `REV008CF` di `.rodata` berisi magic, panjang, padding, 16 byte encoded, dan checksum.
- Tidak ada tabel plaintext; byte yang dibandingkan dihitung dari hasil XOR tabel dengan byte kunci.

## 4. Hypothesis

Karena string versi compiler diambil dari `__VERSION__` dan tertanam di `.comment`, kunci FNV-1a dapat direproduksi persis dari artefak. Ini cukup untuk membalik XOR per byte pada tabel.

## 5. Analysis

1. Jalankan `nm -C compiler_print | grep -E 'compiler_signature|fnv1a'` untuk menemukan fungsi relevan.
2. Baca `.comment` dengan `readelf -p .comment`. Ekstrak versi setelah `GCC: (...)`, yaitu `15.2.0`.
3. Konfirmasi di disassembly bahwa `fnv1a` memakai basis `2166136261` dan mengalikan dengan `16777619` setiap byte.
4. Hitung `key = fnv1a(b"15.2.0")` sebagai unsigned 32-bit.
5. Ekstrak blob `REV008CF`, validasi checksum-nya, lalu untuk `i < len` hitung `encoded[i] ^ ((key >> (8 * (i & 3))) & 0xff)`.
6. Token yang diperoleh adalah `compiler_372`; susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- readelf
- nm
- objdump
- Ghidra
- Python

## 7. Solution Explanation

Verifier tidak meng-hardcode versi compiler. Ia membaca artefak, mengekstrak versi GCC dari pola string compiler, menghitung FNV-1a 32-bit, lalu memakai byte kunci yang sama seperti program. Dengan demikian verifier tetap terikat pada sidik yang benar-benar ada di binary.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/medium/rev-008-the-compilers-fingerprint/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag untuk artefak yang valid. Jika sidik compiler tidak ditemukan, tidak unik, atau blob/checksum rusak, verifier gagal.

## 9. Learning Points

- Toolchain meninggalkan jejak di `.comment` dan kadang di simbol atau prologue.
- Hash non-kriptografis seperti FNV-1a mudah direproduksi jika konstanta dan inputnya diketahui.
- Kunci yang diturunkan dari metadata build membuat verifier harus membaca artefak, bukan konstanta tetap.
