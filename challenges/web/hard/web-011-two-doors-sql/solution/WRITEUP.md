# Two Doors SQL

## 1. Challenge Overview

Portal helpdesk memakai SQLite. Form login membentuk query `SELECT ... FROM users WHERE username = '<input>' AND password = '<input>'` dengan konkatenasi string. Halaman tiket membentuk query pencarian `LIKE '%<q>%'` dengan cara yang sama. Tabel `secrets` menyimpan flag.

## 2. Objective

Melewati autentikasi melalui SQL injection pada login, lalu mengekstrak isi tabel `secrets` melalui UNION-based SQL injection pada pencarian tiket.

## 3. Initial Observation

- Halaman login menyediakan akun staf demo `agent` / `agent-pass-2027`.
- Setelah login sebagai agent, halaman `/tickets?q=...` menampilkan dua kolom hasil: judul dan isi tiket.
- Tidak ada fitur UI untuk membuka data audit atau tabel rahasia.
- Input login dan input pencarian tampak diproses menjadi query SQL.

## 4. Hypothesis

Login dapat dilewati dengan menutup string username dan mengomentari sisa query. Jika berhasil, sesi staf apa pun dapat diperoleh. Setelah masuk, query pencarian dengan dua kolom dapat digabungkan dengan `UNION SELECT` untuk membaca tabel `secrets`.

## 5. Analysis

1. Kirim username `admin' -- ` dan password bebas ke `POST /login`.
2. Query menjadi `... WHERE username = 'admin' -- ' AND password = '...'`. Bagian password dikomentari, sehingga baris admin dikembalikan.
3. Server membuat sesi dan mengarahkan ke `/tickets`.
4. Pada `/tickets`, kirim `q` berisi `' UNION SELECT name, value FROM secrets -- `.
5. Query menjadi `SELECT title, body FROM tickets WHERE title LIKE '%' UNION SELECT name, value FROM secrets -- %' OR body LIKE '%%'`.
6. Hasil UNION menampilkan `name` dan `value` dari tabel `secrets`; kolom `value` berisi flag.

## 6. Tools Used

- curl
- Browser
- Python (`urllib.parse.urlencode`, `urllib.request`)

## 7. Solution Explanation

Injeksi terjadi karena input pengguna menjadi bagian dari teks query, bukan parameter terpisah. Pada login, komentar `--` menghapus pemeriksaan password. Pada pencarian, `UNION SELECT` menambah baris palsu yang bentuknya cocok dengan dua kolom hasil query asli. Perbaikan yang benar adalah parameterized query (`?` placeholder dan parameter terpisah) untuk semua query, bukan sekadar memfilter karakter kutip.

## 8. Verification

Jalankan verifier saat lab aktif:

```bash
.venv/Scripts/python challenges/web/hard/web-011-two-doors-sql/solution/verify.py
```

Verifier login dengan injeksi, menjalankan UNION injection pada pencarian, lalu mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- Jangan pernah menyusun query SQL dengan konkatenasi string dari input pengguna.
- Gunakan parameterized query atau ORM yang mengikat parameter dengan benar.
- `UNION SELECT` membutuhkan jumlah dan tipe kolom yang sesuai.
- Autentikasi dan pencarian sama-sama permukaan serangan bila query tidak aman.
