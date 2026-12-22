# Polyglot Avatar

## 1. Challenge Overview

Avatar Forge menerima upload multipart di `/upload`. Server hanya memeriksa header `Content-Type` dari bagian multipart. Nama file diambil dengan `basename` lalu disimpan di `/srv/uploads`. Saat file `.py` diminta melalui `/uploads/<nama>.py`, server menjalankannya dengan Python untuk menghasilkan pratinjau.

## 2. Objective

Mengunggah file Python yang lolos pemeriksaan `Content-Type: image/png`, lalu memanggil endpoint pratinjau agar kode tersebut dijalankan dan membaca flag dari environment layanan.

## 3. Initial Observation

- Halaman upload hanya menjelaskan kebijakan `Content-Type: image/png`.
- Form HTML biasa akan mengirim MIME berdasarkan ekstensi file, sehingga file `.py` biasa ditolak.
- Server tidak memeriksa magic bytes, ekstensi, atau isi file.
- File `.py` di `/uploads/` dijalankan sebagai proses anak dengan environment layanan, termasuk `LAB_FLAG`.
- Direktori upload berada di tmpfs terbatas; container berjalan tanpa akses jaringan dan tanpa hak istimewa.

## 4. Hypothesis

Jika `Content-Type` dapat dipalsukan menjadi `image/png` sementara nama file tetap `preview.py`, validasi akan lolos. Endpoint `/uploads/preview.py` kemudian akan mengeksekusi file tersebut.

## 5. Analysis

1. Buat file `preview.py` berisi kode yang mencetak `os.environ["LAB_FLAG"]`.
2. Unggah dengan curl: `-F "file=@preview.py;type=image/png"` ke `/upload`.
3. Server memeriksa `part.get_content_type() == "image/png"`, lolos, lalu menyimpan file sebagai `preview.py`.
4. Buka `GET /uploads/preview.py`. Server menjalankan file dengan `python -I` dan mengembalikan stdout.
5. Output berisi flag.

## 6. Tools Used

- curl
- Python
- Browser

## 7. Solution Explanation

Validasi upload tidak boleh bergantung pada `Content-Type` dari klien. Server juga tidak boleh menyimpan file dengan ekstensi asli di direktori yang diproses sebagai kode. Kombinasi keduanya memungkinkan unggah kode berbahaya. Dalam aplikasi nyata, dampaknya bisa menjadi eksekusi kode di server. Perbaikan mencakup validasi magic bytes dan dekode gambar, penamaan ulang file, membatasi ekstensi, menyimpan di luar web root atau object storage, menyajikan dengan `Content-Disposition: attachment`, dan tidak pernah mengeksekusi file upload.

## 8. Verification

Jalankan verifier saat lab aktif:

```bash
.venv/Scripts/python challenges/web/hard/web-012-polyglot-avatar/solution/verify.py
```

Verifier mengunggah `preview.py` dengan MIME palsu, memanggil `/uploads/preview.py`, lalu mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- `Content-Type` dari klien hanya klaim, bukan bukti.
- Periksa isi file (magic bytes), ekstensi, ukuran, dan nama file di server.
- Jangan menyimpan upload di direktori yang dapat mengeksekusi kode.
- Jangan pernah menjalankan file yang diunggah pengguna.
