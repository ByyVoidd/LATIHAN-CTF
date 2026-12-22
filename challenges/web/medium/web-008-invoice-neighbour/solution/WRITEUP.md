# Invoice Neighbour

## 1. Challenge Overview

Portal faktur menampilkan faktur berdasarkan parameter `id`. Akun `guest` hanya memiliki faktur `1001`, tetapi endpoint `/invoice?id=...` tidak memeriksa pemilik objek dengan benar. Faktur `1002` milik tim keuangan memuat catatan internal berisi flag.

## 2. Objective

Membuktikan adanya IDOR dengan mengakses faktur milik pengguna lain menggunakan sesi `guest`, lalu menemukan flag di catatan internal.

## 3. Initial Observation

- Login demo: `guest` / `guestpass`.
- Setelah login, `/invoices` hanya menampilkan faktur `#1001`.
- URL detail berbentuk `/invoice?id=1001`.
- Server memeriksa sesi login, tetapi tidak membandingkan pemilik faktur dengan pengguna sesi.

## 4. Hypothesis

Karena nomor faktur berurutan dan endpoint hanya membutuhkan sesi yang valid, mengubah `id` ke `1002` akan menampilkan faktur pelanggan lain.

## 5. Analysis

1. Login sebagai guest dan salin cookie sesi.
2. Buka `/invoice?id=1001` untuk melihat format halaman.
3. Ubah `id` menjadi `1002` tanpa mengubah cookie.
4. Server mengembalikan halaman faktur `Northwind Latihan Pty` beserta catatan internal.
5. Catatan internal tersebut memuat flag.

## 6. Tools Used

- Browser atau curl
- Python (`urllib`, cookie jar)

## 7. Solution Explanation

Ini adalah Insecure Direct Object Reference (IDOR). Autentikasi hanya memastikan pengguna sudah login; otorisasi tingkat objek harus memastikan pengguna berhak atas objek tertentu. Server tidak melakukan pengecekan `invoice["owner"] == session_user`, sehingga siapa pun yang memiliki sesi dapat membaca faktur apa pun dengan menebak ID. Perbaikan yang benar adalah memeriksa kepemilikan di server untuk setiap akses objek, atau memakai identifier acak yang tidak dapat ditebak sebagai lapisan tambahan.

## 8. Verification

Jalankan verifier saat lab aktif:

```bash
.venv/Scripts/python challenges/web/medium/web-008-invoice-neighbour/solution/verify.py
```

Verifier login sebagai guest, membuka faktur sendiri, lalu mengakses faktur `1002` dan mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- Autentikasi tidak sama dengan otorisasi.
- Setiap akses ke objek harus memeriksa kepemilikan atau izin, bukan hanya status login.
- ID berurutan memudahkan enumerasi; tetap perlu otorisasi walaupun ID acak dipakai.
- Uji akses horizontal dengan dua akun berbeda untuk menemukan IDOR.
