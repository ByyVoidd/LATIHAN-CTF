# Mass Assignment Market

## 1. Challenge Overview

API pasar memiliki endpoint `PUT /api/profile` untuk memperbarui profil. Dokumentasi hanya menyebut `display_name` dan `note`, tetapi server menerima field `role` dari payload JSON yang sama. Akun `guest` awalnya memiliki role `member`.

## 2. Objective

Memanfaatkan mass assignment untuk mengubah role akun `guest` menjadi `admin`, lalu membaca laporan admin di `/api/admin/export`.

## 3. Initial Observation

- Panduan API menyebut akun demo `guest` / `guestpass`.
- `POST /api/login` mengembalikan token Bearer.
- `GET /api/profile` menampilkan field `username`, `display_name`, `role`, dan `note`.
- `GET /api/admin/export` mengembalikan `403` untuk role `member`.
- Dokumentasi `PUT /api/profile` hanya menyebut `display_name` dan `note`, tetapi tidak menjelaskan bagaimana server memfilter field.

## 4. Hypothesis

Server mungkin melakukan binding langsung dari JSON ke objek profil dengan daftar field yang terlalu longgar. Jika `role` termasuk field yang di-bind, klien dapat menaikkan hak aksesnya sendiri.

## 5. Analysis

1. Login sebagai guest dan simpan token Bearer.
2. Kirim `PUT /api/profile` dengan body `{"role":"admin"}`.
3. Respons memperlihatkan `role` berubah menjadi `admin`.
4. Panggil `GET /api/admin/export` dengan token yang sama.
5. Respons JSON memuat flag pada field `flag`.

## 6. Tools Used

- curl atau HTTP client
- Python (`urllib.request`, `json`)

## 7. Solution Explanation

Mass assignment terjadi ketika data dari klien di-bind otomatis ke atribut internal tanpa daftar izin yang ketat. Di sini, developer memakai daftar field yang sama untuk membaca dan memperbarui profil, sehingga `role` ikut dapat diubah. Perbaikan yang benar adalah memakai skema input terpisah yang hanya memuat field yang boleh diubah pengguna, lalu menetapkan field sensitif seperti `role` hanya dari logika server.

## 8. Verification

Jalankan verifier saat lab aktif:

```bash
.venv/Scripts/python challenges/web/medium/web-010-mass-assignment-market/solution/verify.py
```

Verifier login, mengirim `role: admin` ke endpoint profil, memanggil endpoint admin, lalu mencetak flag. Exit code `0` menandakan berhasil.

## 9. Learning Points

- Jangan bind input klien langsung ke model internal.
- Gunakan skema input terpisah (allowlist) untuk create dan update.
- Field sensitif seperti `role`, `is_admin`, dan `balance` tidak boleh dapat diubah dari payload biasa.
- Uji API dengan field tambahan di luar dokumentasi untuk menemukan mass assignment.
