# The Backup That Stayed

## 1. Challenge Overview

Artefak `public/site_backup.zip` adalah arsip backup situs staging. Di dalamnya ada `robots.txt`, catatan deployment, halaman publik, dan file `.env.bak` yang masih menyimpan potongan rahasia.

## 2. Objective

Memeriksa isi arsip backup, menemukan file sensitif yang tertinggal, dan menggabungkan bagian flag menjadi satu nilai utuh.

## 3. Initial Observation

- `unzip -l site_backup.zip` menampilkan folder `site_backup/` dengan file `robots.txt`, `backup/README.txt`, `backup/.env.bak`, dan `public/index.html`.
- `robots.txt` melarang `/backup/` dan `/internal/notes.txt`.
- `README.txt` berisi daftar pembersihan deployment yang belum selesai, termasuk menghapus `.env.bak`.
- `.env.bak` memuat tiga variabel `FLAG_PART_A`, `FLAG_PART_B`, dan `FLAG_PART_C`.

## 4. Hypothesis

Backup tersebut dibuat sebelum pembersihan selesai. Ketiga variabel `FLAG_PART_*` adalah potongan flag yang harus digabungkan berurutan.

## 5. Analysis

1. Buka arsip tanpa mengeksekusi file apa pun di dalamnya.
2. Baca `robots.txt` untuk menemukan lokasi yang dianggap sensitif.
3. Periksa `backup/README.txt` dan temukan rujukan ke `.env.bak`.
4. Ambil nilai ketiga variabel `FLAG_PART_*`.
5. Gabungkan A, B, lalu C tanpa pemisah tambahan.

## 6. Tools Used

- `unzip -l` dan `unzip -p`
- Python (`zipfile`)
- Text editor

## 7. Solution Explanation

Kesalahan utama ada pada proses deployment: arsip backup yang memuat konfigurasi sensitif diletakkan di lokasi yang dapat diakses. File `.env.bak` sengaja tidak berisi flag utuh, melainkan tiga bagian. Setelah robot dan catatan pengembangan diikuti, ketiga bagian digabungkan dan membentuk flag yang valid. Pada sistem nyata, kebocoran backup dapat membuka kredensial database, kunci API, dan rahasia lain yang jauh lebih berbahaya.

## 8. Verification

Jalankan:

```bash
.venv/Scripts/python challenges/web/easy/web-004-backup-that-stayed/solution/verify.py
```

Verifier membuka arsip, mencari file `.env.bak`, menggabungkan `FLAG_PART_A`, `FLAG_PART_B`, dan `FLAG_PART_C`, lalu mencetak flag. Exit code `0` berarti berhasil.

## 9. Learning Points

- Backup dan file sementara harus disimpan di luar web root dan dihapus setelah dipakai.
- robots.txt bukan mekanisme keamanan; ia justru dapat menunjukkan lokasi sensitif.
- File tersembunyi seperti `.env.bak` tetap ikut terbawa dalam arsip.
- Jangan pernah membuka arsip dari sumber tidak tepercaya dengan ekstraksi langsung ke folder kerja.
