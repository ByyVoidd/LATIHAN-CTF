# Shelf Escape

## 1. Challenge Overview

File Shelf menyajikan file melalui `/download?file=<nama>`. File publik disimpan di `/srv/www`, sedangkan file rahasia layanan disimpan di `/srv/secret/flag.txt`. Server menggabungkan input pengguna dengan web root tanpa validasi batas direktori.

## 2. Objective

Memanfaatkan path traversal pada parameter `file` untuk membaca `/srv/secret/flag.txt`, lalu memperoleh flag.

## 3. Initial Observation

- Beranda menautkan `welcome.txt` dan `manuals/guide.txt`.
- Panduan menyebut file publik berada di web root dan hanya file di bawah web root yang seharusnya dapat diakses.
- Nilai parameter `file` diteruskan langsung ke penggabungan path.
- Tidak ada pemeriksaan bahwa path hasil resolve tetap berada di bawah `/srv/www`.

## 4. Hypothesis

Jika server memakai `os.path.join("/srv/www", user_input)` lalu membaca path hasilnya, `../secret/flag.txt` akan mengarah ke `/srv/secret/flag.txt`.

## 5. Analysis

1. Buka `/download?file=welcome.txt` untuk memastikan format respons.
2. Buka `/download?file=manuals/guide.txt` untuk melihat bahwa subdirektori relatif didukung.
3. Kirim `GET /download?file=../secret/flag.txt`.
4. Path menjadi `/srv/www/../secret/flag.txt`, yang oleh sistem operasi dinormalisasi menjadi `/srv/secret/flag.txt`.
5. Respons berisi flag.

## 6. Tools Used

- Browser atau curl
- Python (`urllib.parse.quote`, `urllib.request`)

## 7. Solution Explanation

Path traversal terjadi ketika input pengguna dipakai untuk membentuk path file tanpa normalisasi dan pemeriksaan prefix. Normalisasi `..` dilakukan oleh sistem operasi saat file dibuka, sehingga pengecekan string sederhana pun sering tidak cukup. Perbaikan yang tepat adalah menyelesaikan path (`resolve`), memastikan path hasil resolve masih berada di dalam direktori yang diizinkan, menolak symlink, dan idealnya memakai daftar ID file yang diizinkan, bukan nama file bebas.

## 8. Verification

Jalankan verifier saat lab aktif:

```bash
.venv/Scripts/python challenges/web/medium/web-009-shelf-escape/solution/verify.py
```

Verifier membaca file publik terlebih dahulu, lalu mengirim path traversal ter-encode ke `/download` dan mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- Jangan pernah memakai input pengguna langsung sebagai path file.
- Resolve path dan periksa bahwa hasilnya tetap di dalam direktori yang diizinkan.
- Tolak `..`, path absolut, null byte, dan symlink.
- Pertimbangkan pemetaan ID file yang terdaftar untuk mengurangi risiko traversal.
