# Header Trio

## 1. Challenge Overview

Respons dari proxy diagnostik memiliki body ringkas dan tiga header kustom: `X-Diag-Method`, `X-Diag-Service`, dan `X-Diag-Region`. Body menjelaskan bahwa flag disusun dengan pola `LKS{method_service_region}`.

## 2. Objective

Membaca header kustom dengan benar lalu menyusun flag sesuai pola yang diberikan.

## 3. Initial Observation

- Body berisi `flag_format=LKS{method_service_region}`.
- Terdapat header `X-Diag-Method: headers`, `X-Diag-Service: tell`, dan `X-Diag-Region: the_story`.
- Tidak ada flag utuh di body atau di satu header saja.

## 4. Hypothesis

Setiap placeholder pada pola mewakili satu header: `method` dari `X-Diag-Method`, `service` dari `X-Diag-Service`, dan `region` dari `X-Diag-Region`.

## 5. Analysis

1. Pisahkan blok header dan body pada baris kosong pertama.
2. Ambil nilai ketiga header `X-Diag-*`.
3. Susun flag dengan pola `LKS{method_service_region}` memakai nilai header tersebut. Penulisan dilakukan case-sensitive sesuai nilai header.
4. Bandingkan dengan format flag yang diwajibkan platform.

## 6. Tools Used

- Text editor
- Python
- curl (opsional untuk mengambil header langsung)

## 7. Solution Explanation

Header kustom adalah bagian dari respons HTTP yang sering diabaikan. Di sini, body hanya memberi petunjuk format, sedangkan nilai sebenarnya ada di header. Dengan membaca `X-Diag-Method`, `X-Diag-Service`, dan `X-Diag-Region`, peserta dapat menyusun flag lengkap. Dalam aplikasi nyata, header debug atau header proxy yang tidak sengaja dikirim ke publik dapat membocorkan versi, token, atau metadata internal.

## 8. Verification

Jalankan:

```bash
.venv/Scripts/python challenges/web/easy/web-002-header-trio/solution/verify.py
```

Verifier membaca header dari artefak, menyusun flag sesuai pola, lalu mencetak hasilnya. Exit code `0` berarti flag berhasil dibentuk.

## 9. Learning Points

- Respons HTTP terdiri atas status line, header, dan body; ketiganya dapat memuat informasi.
- Header kustom dengan awalan `X-` bukan standar dan sering dipakai untuk metadata internal.
- Jangan mengirim header diagnostik atau debug ke pengguna publik.
