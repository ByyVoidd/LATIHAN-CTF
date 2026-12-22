# Reset Roulette

## 1. Challenge Overview

Portal operator memiliki fitur lupa password yang tidak mengirim token melalui saluran rahasia. Server membuat token 6 karakter heksadesimal dari `username` dan tanggal UTC. Algoritma yang sama masih tersedia di script publik `/static/reset.js`.

## 2. Objective

Memahami cara token reset dibuat, menghitung token yang valid untuk akun `operator`, mereset password, lalu mengakses `/admin` untuk memperoleh flag.

## 3. Initial Observation

- Halaman login memuat `<script src="/static/reset.js"></script>`.
- Script berisi fungsi `legacyResetToken(username, dateStr)` dengan rolling hash FNV-1a 32-bit.
- `POST /forgot` untuk `username=operator` mengembalikan `utc_date` dan petunjuk bahwa token memakai fungsi legacy tersebut.
- Endpoint `POST /reset` menerima `username`, `token`, dan `new_password`.

## 4. Hypothesis

Token hanya bergantung pada username dan tanggal UTC, dua nilai yang mudah diketahui. Jika token dapat dihitung ulang, penyerang dapat mereset password operator tanpa akses ke email atau rahasia lain.

## 5. Analysis

1. Ambil script `/static/reset.js` dan pahami fungsi `legacyResetToken`.
2. Fungsi membentuk string `username + ":" + dateStr`, lalu menjalankan FNV-1a 32-bit dan mengambil 6 digit hex pertama.
3. Panggil `POST /forgot` untuk mendapatkan `utc_date` server.
4. Hitung token dengan masukan `operator:<utc_date>`.
5. Kirim `POST /reset` dengan token tersebut dan password baru.
6. Login dengan password baru, lalu buka `/admin`.

## 6. Tools Used

- Browser developer tools atau curl
- Python (implementasi ulang FNV-1a dan HTTP client)

## 7. Solution Explanation

Reset password seharusnya memakai token acak dengan masa berlaku pendek yang dikirim melalui saluran terverifikasi. Di sini, token hanya 24 bit efektif dan dapat dihitung dari data publik. Setelah password operator diganti, penyerang bisa login sebagai operator dan membaca flag di halaman admin. Sistem nyata dengan kelemahan ini dapat diambil alih sepenuhnya.

## 8. Verification

Jalankan verifier saat lab aktif:

```bash
.venv/Scripts/python challenges/web/medium/web-007-reset-roulette/solution/verify.py
```

Verifier mengambil tanggal dari `/forgot`, menghitung token, mereset password, login, lalu membaca `/admin` dan mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- Token reset harus acak, cukup panjang, sekali pakai, dan memiliki masa berlaku singkat.
- Jangan menaruh algoritma pembuatan token atau secret di sisi klien.
- Data yang dapat diprediksi seperti username dan tanggal bukan dasar yang aman untuk token autentikasi.
- Rate limit dan verifikasi kepemilikan akun penting pada alur reset.
