# Strings Don't Lie

## 1. Challenge Overview

`beacon_strings` adalah ELF 64-bit x86-64 bertipe EXEC yang dikompilasi statis dan sudah di-strip. Program ini hanya mencetak pesan status sederhana, tetapi bagian `.rodata` menyimpan catatan latihan yang lebih panjang daripada yang ditampilkan saat program dijalankan.

## 2. Objective

Menemukan lookup code yang tertanam di artefak lalu membentuk flag dengan pola `LKS{rev_<token>}`.

## 3. Initial Observation

- `readelf -h` menunjukkan mesin x86-64 dan tipe `EXEC`; tidak ada interpreter dinamis.
- Simbol fungsi sudah dihilangkan sehingga nama `main` tidak muncul di tabel simbol.
- `strings` memperlihatkan pesan `beacon ready`, `offline static artifact`, `REV001 training beacon`, `field relay note`, dan baris `lookup code = ...`.
- Program tidak membaca argumen maupun input interaktif; nilainya murni statis.

## 4. Hypothesis

Lookup code tidak ditampilkan oleh jalur eksekusi utama, sehingga kemungkinan besar ia hanya disimpan sebagai literal di `.rodata` dan bisa dipulihkan dengan inspeksi string atau dump section.

## 5. Analysis

1. Identifikasi file dengan `readelf -h` dan `readelf -S` untuk memastikan ELF64 serta menemukan section `.rodata`.
2. Jalankan `strings -t x beacon_strings` atau buka `Defined Strings` di Ghidra.
3. Perhatikan baris `REV001 training beacon`, `field relay note`, dan `lookup code = ` yang berurutan di area yang sama.
4. Ambil teks setelah `lookup code = ` hingga newline atau terminator NUL. Pada artefak ini nilainya adalah `lantern_204`.
5. Susun flag dengan menambahkan awalan `rev_` pada token tersebut sesuai format `LKS{rev_<token>}`.

## 6. Tools Used

- GNU strings
- readelf
- hex editor atau Ghidra
- Python

## 7. Solution Explanation

Literal lookup code tidak dihapus oleh compiler karena ditandai `used` dan diletakkan di `.rodata`. Verifier membaca artefak, memastikan file adalah ELF, mencari penanda `lookup code = ` tepat satu kali, mengambil nilai sampai newline atau NUL, memeriksa charset token, lalu membentuk keluaran flag. Jika file diubah atau penanda dihapus, verifier gagal dan tidak mencetak flag.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/easy/rev-001-strings-dont-lie/solution/verify.py
```

Verifier mencetak flag yang benar dan keluar dengan kode `0`. Pada artefak yang diubah atau rusak, verifier keluar dengan kode bukan nol tanpa mencetak flag.

## 9. Learning Points

- Section `.rodata` sering menyimpan konstanta dan string yang tidak terlihat di output normal.
- Metadata ELF membantu memilih pendekatan analisis sebelum membuka disassembler.
- Token yang diekstrak belum tentu sama dengan flag; aturan perakitan flag tetap harus diikuti.
