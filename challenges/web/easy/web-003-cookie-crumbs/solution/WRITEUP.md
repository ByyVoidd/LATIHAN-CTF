# Cookie Crumbs

## 1. Challenge Overview

Artefak berisi pasangan respons HTTP dari portal akun. Server mengirim tiga cookie: `lab_theme`, `lab_note`, dan `lab_session`. Cookie `lab_note` berisi string heksadesimal yang jauh lebih panjang daripada nilai cookie lain.

## 2. Objective

Menemukan cookie yang memuat data sensitif dan mendekodenya untuk memperoleh flag.

## 3. Initial Observation

- `lab_theme=dark` terlihat seperti preferensi tampilan.
- `lab_session=guest` terlihat seperti penanda sesi tamu.
- `lab_note` berisi deretan karakter `0-9a-f` dengan panjang genap dan memiliki atribut `HttpOnly`.

## 4. Hypothesis

Nilai `lab_note` adalah representasi heksadesimal dari byte teks. Atribut `HttpOnly` hanya mencegah JavaScript membaca cookie; atribut itu tidak mengenkripsi isi cookie.

## 5. Analysis

1. Ambil nilai `lab_note` dari header `Set-Cookie` yang sesuai.
2. Setiap dua karakter heksadesimal mewakili satu byte.
3. Konversi dengan `bytes.fromhex(value).decode("utf-8")`.
4. Hasil decode adalah flag.

## 6. Tools Used

- Python (`bytes.fromhex`)
- Text editor
- Browser developer tools (opsional untuk melihat cookie)

## 7. Solution Explanation

Cookie tidak dirancang sebagai tempat menyimpan rahasia. Cookie disimpan dan dikirim oleh browser, sehingga pengguna dapat melihat, menyalin, bahkan mengubah nilainya. Di sini, encoding heksadesimal hanya menyamarkan isi. Setelah nilai `lab_note` didekode, flag langsung terlihat. Dalam aplikasi nyata, data sensitif seperti flag, token, atau peran pengguna tidak boleh disimpan di cookie tanpa perlindungan yang tepat, dan rahasia server tidak boleh dikirim ke klien sama sekali.

## 8. Verification

Jalankan:

```bash
.venv/Scripts/python challenges/web/easy/web-003-cookie-crumbs/solution/verify.py
```

Verifier mengambil nilai cookie `lab_note`, mendekode heksadesimal, lalu mencetak flag. Exit code `0` menandakan verifikasi berhasil.

## 9. Learning Points

- `Set-Cookie` mengirim cookie dari server ke browser.
- `HttpOnly` membatasi akses JavaScript, tetapi bukan enkripsi.
- Encoding heksadesimal mudah dibalik; jangan gunakan sebagai perlindungan rahasia.
- Cookie berada di sisi klien dan harus dianggap dapat dibaca serta dimodifikasi pengguna.
