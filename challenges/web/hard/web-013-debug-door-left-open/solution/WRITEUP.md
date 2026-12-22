# Debug Door Left Open

## 1. Challenge Overview

Portal status staging menyisakan `robots.txt` yang menyebut `/internal/` dan `/debug`, direktori internal yang dapat diakses, serta `config.backup` yang membocorkan desain endpoint debug. Server memercayai header `X-Forwarded-For` dari klien untuk menganggap request berasal dari proxy lokal `127.0.0.1`.

## 2. Objective

Mengikuti rantai kebocoran informasi dari robots.txt sampai config.backup, mengambil support token melalui `/debug` dengan `X-Forwarded-For` palsu, lalu membuka `/internal/support/export` untuk memperoleh flag.

## 3. Initial Observation

- `/robots.txt` berisi `Disallow: /internal/` dan `Disallow: /debug`.
- `/internal/` menampilkan daftar file, termasuk `config.backup`.
- `config.backup` menyebut `debug_endpoint=/debug`, `debug_trusted_proxy=127.0.0.1`, `export_requires_header=X-Support-Token`, dan `internal_export=/internal/support/export`.
- `/debug` menolak request tanpa header proxy yang dipercaya, tetapi memeriksa `X-Forwarded-For`.
- `/internal/support/export` memerlukan `X-Forwarded-For: 127.0.0.1` dan `X-Support-Token` yang benar.

## 4. Hypothesis

Header `X-Forwarded-For` dikirim oleh klien dan dapat dipalsukan. Jika server hanya memeriksa nilai pertama header tersebut, penyerang dapat berpura-pura menjadi proxy lokal, mendapatkan support token, lalu memakai token itu untuk ekspor.

## 5. Analysis

1. Buka `/robots.txt` dan temukan `/internal/` serta `/debug`.
2. Buka `/internal/` dan baca `/internal/config.backup`.
3. Panggil `/debug` dengan header `X-Forwarded-For: 127.0.0.1`. Respons JSON memuat `support_token`.
4. Panggil `/internal/support/export` dengan `X-Forwarded-For: 127.0.0.1` dan `X-Support-Token: <token>`.
5. Respons JSON memuat flag.

## 6. Tools Used

- curl
- Browser
- Python (`urllib.request`, `json`)

## 7. Solution Explanation

Kombinasi file robots, direktori internal yang terbuka, dan backup konfigurasi membocorkan desain kontrol akses. Pemeriksaan `X-Forwarded-For` juga salah karena header itu berasal dari klien dan dapat dipalsukan bila aplikasi tidak berada di belakang proxy yang mengatur ulang header. Perbaikan: hapus endpoint debug dan file backup dari deployment, matikan directory listing, jangan andalkan header yang dapat dikendalikan klien untuk otorisasi, dan gunakan autentikasi kuat untuk endpoint internal.

## 8. Verification

Jalankan verifier saat lab aktif:

```bash
.venv/Scripts/python challenges/web/hard/web-013-debug-door-left-open/solution/verify.py
```

Verifier membaca robots.txt, direktori internal, dan config.backup, memastikan akses export tanpa token ditolak, lalu mengambil token dari `/debug` dan membuka export untuk mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- robots.txt bukan mekanisme keamanan; ia justru dapat membocorkan path.
- Jangan tinggalkan file backup konfigurasi di web root.
- Jangan percayai `X-Forwarded-For` untuk otorisasi tanpa proxy tepercaya yang menimpa header.
- Endpoint debug harus dinonaktifkan di lingkungan produksi.
