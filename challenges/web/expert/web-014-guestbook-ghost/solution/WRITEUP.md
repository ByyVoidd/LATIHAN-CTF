# Guestbook Ghost

## 1. Challenge Overview

Guestbook menyimpan catatan dari `POST /api/notes` lalu menampilkannya di `/guestbook` melalui `innerHTML`. Filter server hanya menghapus pasangan tag `<script>...</script>`. Bot admin di host membuka `/guestbook` dengan cookie `admin=yes`, dan endpoint `/api/admin/flag` mengembalikan flag untuk sesi admin.

## 2. Objective

Membuat stored XSS yang berjalan di browser admin, membaca flag dari `/api/admin/flag` dengan `fetch` same-origin, mengirim hasilnya ke `/api/collect`, lalu mengambil flag dari kolektor.

## 3. Initial Observation

- Halaman `/guestbook` mengambil daftar catatan dari `/api/notes` dan memasukkan `note.text` ke `innerHTML`.
- `POST /api/notes` menerima JSON `{"text":"..."}` dan menghapus `<script>...</script>` dengan regex.
- Elemen HTML lain dan atribut event tidak disaring.
- `GET /api/admin/flag` membutuhkan cookie `admin=yes`; bot admin menyetel cookie tersebut.
- `POST /api/collect` menyimpan nilai, dan `GET /api/collect` menampilkan daftar nilai.

## 4. Hypothesis

Karena `innerHTML` mem-parse HTML dan filter hanya membuang tag script, payload `<img src=x onerror=...>` akan tersimpan dan dijalankan saat admin membuka guestbook. Handler `onerror` dapat memanggil endpoint flag karena request berasal dari origin yang sama dan membawa cookie admin.

## 5. Analysis

1. Kirim payload ke `POST /api/notes`:

   ```html
   <img src=x onerror="fetch('/api/admin/flag').then(r=>r.text()).then(f=>fetch('/api/collect',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({value:f})}))">
   ```

2. Filter membersihkan tag `<script>`, tetapi `<img>` dan atribut `onerror` tetap utuh.
3. Jalankan bot: `node scripts/xss_bot.mjs http://127.0.0.1:18114`.
4. Bot membuka `/guestbook`; halaman memuat catatan dan `innerHTML` membuat gambar gagal dimuat sehingga `onerror` berjalan.
5. Handler mengambil flag sebagai teks lalu mengirimnya ke `/api/collect` dengan JSON.
6. Ambil hasil melalui `GET /api/collect` dan temukan flag.

## 6. Tools Used

- Browser developer tools
- curl atau Python
- Node.js + Chrome (admin bot host)

## 7. Solution Explanation

Stored XSS terjadi karena data tidak tepercaya disimpan lalu ditampilkan ke pengguna lain. Filter tag `<script>` tidak cukup: banyak elemen lain memiliki atribut event yang dapat mengeksekusi JavaScript. Selain itu, penulisan ke `innerHTML` membuat teks diperlakukan sebagai HTML, bukan teks biasa. Perbaikan yang benar adalah meng-escape atau memakai `textContent` saat menampilkan, menerapkan sanitasi HTML berbasis allowlist bila HTML memang diperlukan, dan memakai Content Security Policy yang ketat. Cookie admin juga sebaiknya `HttpOnly` dan endpoint flag seharusnya memverifikasi peran di server, bukan hanya cookie yang dapat dipalsukan.

## 8. Verification

Jalankan verifier saat lab dan bot tersedia:

```bash
.venv/Scripts/python challenges/web/expert/web-014-guestbook-ghost/solution/verify.py
```

Verifier mengirim payload unik, menjalankan bot, menunggu hasil di `/api/collect`, lalu mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- Jangan memakai `innerHTML` untuk konten dari pengguna.
- Sanitasi harus memahami konteks HTML; memblokir `<script>` saja tidak cukup.
- Stored XSS dapat menyerang pengguna berhak istimewa yang membuka halaman.
- Gunakan `textContent`, sanitasi allowlist, dan CSP untuk pertahanan berlapis.
