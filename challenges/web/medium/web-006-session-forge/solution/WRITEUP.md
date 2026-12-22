# Session Forge

## 1. Challenge Overview

Portal laporan internal memberikan cookie `session` setelah login sebagai guest. Cookie tersebut berisi JSON Base64 yang memuat `user` dan `role`. Server membaca role langsung dari cookie tanpa memeriksa tanda tangan.

## 2. Objective

Menganalisis cookie sesi, mengubah role di dalamnya, lalu mengakses `/admin/export` untuk memperoleh flag.

## 3. Initial Observation

- Halaman login menampilkan akun demo `guest` / `guest123`.
- Setelah login, server mengirim `Set-Cookie: session=<Base64 URL-safe>; Path=/; HttpOnly; SameSite=Lax`.
- Dashboard menampilkan role dari cookie dan menyebut endpoint `/admin/export`.
- Endpoint `/admin/export` mengembalikan `403` untuk role `guest`.

## 4. Hypothesis

Cookie hanya di-encode, bukan ditandatangani. Jika isi cookie diubah menjadi role `admin` dan server tidak memverifikasi integritasnya, `/admin/export` akan mengembalikan flag.

## 5. Analysis

1. Login sebagai guest dan salin nilai cookie `session`.
2. Decode Base64 URL-safe. Hasilnya adalah JSON seperti `{"user":"guest","role":"guest"}`.
3. Ubah nilai `role` menjadi `admin`.
4. Encode ulang JSON ke Base64 URL-safe tanpa padding.
5. Kirim request `GET /admin/export` dengan header `Cookie: session=<cookie baru>`.

Server hanya melakukan decode dan memeriksa `session["role"] == "admin"`, sehingga cookie palsu diterima.

## 6. Tools Used

- Browser developer tools atau cookie jar
- curl
- Python (`base64`, `json`, `urllib`)

## 7. Solution Explanation

Sesi seharusnya berupa penanda acak yang merujuk data di server, atau data yang ditandatangani secara kriptografis. Di sini, seluruh objek sesi disimpan di klien dan tidak dilindungi. Atribut `HttpOnly` hanya mencegah JavaScript membaca cookie; atribut itu tidak mencegah pengguna mengubah cookie melalui developer tools atau HTTP client. Setelah role diubah menjadi `admin`, server memercayai klaim tersebut dan memberikan laporan rahasia.

## 8. Verification

Jalankan verifier saat lab aktif:

```bash
.venv/Scripts/python challenges/web/medium/web-006-session-forge/solution/verify.py
```

Verifier login sebagai guest, memodifikasi cookie, memanggil endpoint admin, lalu mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- Jangan menyimpan data otorisasi yang dapat diubah klien tanpa perlindungan integritas.
- `HttpOnly` bukan tanda tangan digital dan bukan enkripsi.
- Gunakan ID sesi acak yang disimpan di server, atau token yang ditandatangani dan diverifikasi.
- Selalu ambil role dan izin dari sumber tepercaya di server.
