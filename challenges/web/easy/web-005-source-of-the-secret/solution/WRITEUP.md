# Source of the Secret

## 1. Challenge Overview

Artefak berisi modul Python `app.py` dan catatan `README.txt`. Modul hanya menampilkan banner pemeliharaan saat dijalankan langsung, tetapi memiliki fungsi `build_flag()` yang menyusun nilai debug dari dua potongan heksadesimal.

## 2. Objective

Membaca source code, memahami transformasi data, lalu memperoleh nilai yang dihasilkan `build_flag()`.

## 3. Initial Observation

- `app.py` memiliki konstanta `HEX_CHUNKS` berisi dua string panjang.
- Fungsi `_decode()` memakai `bytes.fromhex(...).decode("utf-8")`.
- Fungsi `build_flag()` menggabungkan hasil decode kedua chunk.
- `README.txt` menyebut bahwa `build_flag()` dipakai oleh endpoint debug lama.

## 4. Hypothesis

Kedua string pada `HEX_CHUNKS` adalah representasi heksadesimal dari dua bagian flag. Menggabungkan hasil decode akan menghasilkan flag utuh.

## 5. Analysis

1. Baca `app.py` dari atas ke bawah dan perhatikan fungsi yang tidak dipanggil oleh `render_banner()`.
2. Pahami bahwa `build_flag()` melakukan iterasi pada `HEX_CHUNKS`, mendekode setiap chunk, lalu menggabungkannya dengan `"".join(...)`.
3. Panggil fungsi tersebut, misalnya dengan mengimpor modul dari Python.
4. Perhatikan bahwa tidak perlu menjalankan server atau menebak isi flag.

## 6. Tools Used

- Text editor
- Python (import modul dan pemanggilan fungsi)

## 7. Solution Explanation

Source code adalah dokumentasi perilaku program yang paling akurat. Di sini, banner publik hanya gangguan. Fungsi `build_flag()` memperlihatkan seluruh transformasi: heksadesimal menjadi byte UTF-8, lalu digabung. Dengan menjalankan fungsi itu di lingkungan lokal, flag keluar langsung. Dalam audit nyata, source code yang terekspos dapat membuka logika otorisasi, kunci rahasia, dan endpoint debug yang tidak terlihat dari halaman publik.

## 8. Verification

Jalankan:

```bash
.venv/Scripts/python challenges/web/easy/web-005-source-of-the-secret/solution/verify.py
```

Verifier memuat `public/app.py` tanpa menjalankan server, memanggil `build_flag()`, lalu mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- Jangan menaruh source code debug atau modul internal di direktori publik.
- Source code yang terekspos dapat mengungkap rahasia yang tidak terlihat di UI.
- Membaca kode dan menguji fungsi secara terisolasi lebih aman daripada menebak input.
