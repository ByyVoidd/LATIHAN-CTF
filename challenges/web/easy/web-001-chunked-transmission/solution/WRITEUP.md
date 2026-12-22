# Chunked Transmission

## 1. Challenge Overview

Respons HTTP pada `public/response.http` memakai `Transfer-Encoding: chunked`. Body tidak dikirim sebagai satu blok, melainkan sebagai beberapa chunk yang masing-masing diawali ukuran heksadesimal. Setelah body direkonstruksi, terdapat nilai `clue=` dalam Base64.

## 2. Objective

Merekonstruksi body respons chunked dan mendekode petunjuk di dalamnya untuk memperoleh flag.

## 3. Initial Observation

- Status line: `HTTP/1.1 200 OK`.
- Header penting: `Transfer-Encoding: chunked`.
- Setelah baris kosong, ada baris `35`, lalu baris `clue=...`, lalu `0`.
- Nilai `35` dalam heksadesimal sama dengan 53 desimal, yaitu panjang data chunk.

## 4. Hypothesis

Baris `35` adalah ukuran chunk. Baris berikutnya adalah data chunk sepanjang 53 byte. Baris `0` menandai akhir body. Setelah data digabung, nilai `clue` perlu didekode dari Base64.

## 5. Analysis

1. Pisahkan header dan body pada baris kosong pertama.
2. Baca ukuran chunk dalam basis 16.
3. Ambil data chunk dari baris berikutnya.
4. Ulangi sampai ukuran `0`.
5. Gabungkan data chunk, ambil nilai setelah `clue=`, lalu decode Base64.

Body yang sudah digabung berbentuk:

```text
clue=TEtTe2NodW5rZWRfaHR0cF9pc19ub3RfZW5jcnlwdGlvbn0=
```

## 6. Tools Used

- Python (`base64`, pembacaan file)
- Text editor
- curl atau HTTP client lain untuk eksperimen tambahan

## 7. Solution Explanation

Chunk pertama memiliki ukuran `0x35`. Data chunk berisi `clue=` yang diikuti string Base64. Setelah decode Base64, hasilnya adalah flag yang dicari. Encoding pada HTTP bukan enkripsi dan bukan kontrol akses; data yang dikirim dengan cara ini tetap dapat dibaca oleh siapa pun yang menerima respons.

## 8. Verification

Jalankan verifier resmi dari root proyek:

```bash
.venv/Scripts/python challenges/web/easy/web-001-chunked-transmission/solution/verify.py
```

Verifier membaca artefak, merekonstruksi chunk, melakukan decode Base64, lalu mencetak flag. Exit code `0` menandakan flag berhasil diperoleh.

## 9. Learning Points

- `Transfer-Encoding: chunked` mengubah cara body dikirim, bukan keamanan isinya.
- Ukuran chunk ditulis dalam heksadesimal dan chunk terakhir berukuran nol.
- Encoding seperti Base64 mudah dibalik dan tidak boleh dipakai untuk melindungi rahasia.
