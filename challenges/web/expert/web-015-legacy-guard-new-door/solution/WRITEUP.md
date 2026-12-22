# Legacy Guard, New Door

## 1. Challenge Overview

API ledger memiliki dua versi endpoint ekspor admin. Endpoint v1 `GET /api/v1/admin/ledger/export` memeriksa role admin dan menolak akun auditor. Endpoint v2 `GET /api/v2/admin/ledger/export` ditambahkan dengan pemeriksaan sesi, header `X-Ledger-Region`, dan `X-Period-Key`, tetapi lupa memeriksa role admin. Dokumentasi OpenAPI v2 tersedia di `/api/v2/openapi.json`.

## 2. Objective

Sebagai auditor, menemukan endpoint ekspor v2 melalui API v2, mengambil kunci periode dari endpoint detail periode, lalu memanggil ekspor v2 dengan header yang dibutuhkan untuk memperoleh flag.

## 3. Initial Observation

- Akun demo `auditor` / `audit-pass-2027` memiliki role `auditor` dan region `north`.
- `GET /api/v2/status` menautkan dokumentasi `/api/v2/openapi.json` dan endpoint legacy v1.
- OpenAPI v2 mencantumkan `/api/v2/admin/ledger/export` dengan parameter header `X-Ledger-Region` dan `X-Period-Key`.
- `GET /api/v1/admin/ledger/export` mengembalikan `403 admin_role_required` untuk auditor.
- `GET /api/ledger/periods` menampilkan periode aktif `p-2027-q4`, dan detail periodenya mengembalikan `access_key`.

## 4. Hypothesis

Endpoint v2 hanya memeriksa bahwa pengguna sudah login, header region cocok, dan kunci periode valid. Jika role admin tidak diperiksa, auditor dapat memakai kunci periode yang dapat dibaca lewat endpoint detail untuk membuka ekspor.

## 5. Analysis

1. Login lewat `POST /api/login` dengan JSON akun auditor. Simpan cookie `sid`.
2. Baca `GET /api/v2/status` lalu `GET /api/v2/openapi.json`.
3. Konfirmasi `GET /api/v1/admin/ledger/export` mengembalikan `403`.
4. Ambil `GET /api/ledger/periods`, temukan `p-2027-q4`.
5. Ambil `GET /api/ledger/periods/p-2027-q4` dan salin `access_key`.
6. Panggil `GET /api/v2/admin/ledger/export` dengan cookie sesi, `X-Ledger-Region: north`, dan `X-Period-Key: <access_key>`.
7. Respons JSON memuat flag.

## 6. Tools Used

- curl
- Python (`urllib.request`, `http.cookiejar`, `json`)
- Browser

## 7. Solution Explanation

Ini adalah broken access control akibat inkonsistensi antarversi API. Endpoint v1 menerapkan pemeriksaan role, sedangkan endpoint v2 hanya memeriksa autentikasi dan header yang dapat dibaca atau dikumpulkan pengguna terautentikasi. Kunci periode tidak seharusnya tersedia untuk auditor, dan endpoint admin seharusnya menolak semua non-admin secara default. Perbaikan yang benar: pusatkan pemeriksaan otorisasi yang sama untuk semua versi endpoint admin, jangan mengandalkan header sebagai pengganti role, batasi akses ke kunci periode, dan uji setiap endpoint baru dengan akun berhak rendah.

## 8. Verification

Jalankan verifier saat lab aktif:

```bash
.venv/Scripts/python challenges/web/expert/web-015-legacy-guard-new-door/solution/verify.py
```

Verifier login sebagai auditor, memastikan v1 menolak, membaca OpenAPI dan kunci periode, memanggil ekspor v2, lalu mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- Setiap endpoint baru harus mewarisi pemeriksaan otorisasi yang sama.
- Autentikasi dan header khusus bukan pengganti pemeriksaan role.
- Hindari membocorkan kunci internal ke pengguna berhak rendah.
- Gunakan prinsip deny-by-default dan uji akses horizontal/vertikal untuk setiap versi API.
