# Dynamic Clues

## 1. Challenge Overview

`dyn_probe` adalah ELF64 statis stripped tanpa argumen. Ia mencetak `[probe] mode=offline`, `[probe] transport=synthetic`, dan `result=<token>`. Tidak ada koneksi jaringan atau akses file di luar input standar.

## 2. Objective

Mengamati hasil runtime dan/atau melakukan tracing terhadap loop `putchar`, lalu merekonstruksi token untuk membentuk flag `LKS{rev_<token>}`.

## 3. Initial Observation

- `run_note.txt` menyarankan menjalankan binary di WSL atau container sementara dengan `--network none`, `--read-only`, dan mount proyek hanya-baca.
- Binary tidak memerlukan argumen; outputnya deterministik dan dapat direproduksi.
- Blob `REV010DY` di `.rodata` memuat panjang token, padding, 16 word 32-bit, dan checksum.
- Setiap word memiliki high byte `i + 1` dan low byte `karakter ^ 0x5A`.

## 4. Hypothesis

Output `result=` berasal langsung dari loop yang membaca low byte array words lalu melakukan XOR `0x5A`. Dengan menjalankan program di lingkungan aman, nilai itu bisa diamati; dengan menganalisis blob, nilai yang sama bisa direkonstruksi secara statis.

## 5. Analysis

1. Baca `run_note.txt` untuk panduan isolasi. Contoh: `docker run --rm --network none --read-only --cap-drop ALL -v "$PWD:/work:ro" debian:stable-slim /work/dyn_probe` atau jalankan langsung di WSL yang tidak membutuhkan jaringan.
2. Amati output dan catat nilai setelah `result=`.
3. Untuk verifikasi, buka `main` di Ghidra atau `objdump -d`. Perhatikan loop yang memanggil `putchar((words[i] ^ 0x5A) & 0xff)`.
4. Ekstrak blob `REV010DY`; validasi checksum FNV-1a, lalu baca `len` dan array 16 word little-endian.
5. Untuk `i < len`, hitung `(words[i] ^ 0x5A) & 0xff`; hasilnya adalah `dyn_trace_512`.
6. Susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- WSL atau container terisolasi
- GDB
- ltrace
- objdump
- Ghidra
- Python

## 7. Solution Explanation

Verifier hanya membaca artefak secara statis: ia memvalidasi blob `REV010DY`, mengambil panjang serta word, lalu menerapkan XOR `0x5A` pada low byte setiap word. Pendekatan ini memastikan verifier dapat berjalan tanpa eksekusi biner dan tetap merujuk data asli artefak.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/medium/rev-010-dynamic-clues/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag untuk artefak asli. Jika file `dyn_probe` diubah, magic, ukuran, atau checksum tidak cocok sehingga verifier gagal.

## 9. Learning Points

- Analisis dinamis harus dilakukan di lingkungan terisolasi tanpa jaringan dan tanpa host mount yang luas.
- Observasi output runtime dapat mengonfirmasi hasil rekonstruksi statis.
- Struktur data runtime seperti high/low byte dapat menjadi petunjuk indeks dan transformasi.
