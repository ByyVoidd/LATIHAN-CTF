# Signature Under Suspicion

## 1. Challenge Overview

`bundle.json` berisi empat record pesan dengan signature RSA dan satu public key. Signature mengikuti skema EMSA-PKCS1-v1_5 dengan SHA-256. Tugasnya adalah menentukan record yang benar-benar ditandatangani oleh private key yang sesuai.

## 2. Objective

Memverifikasi setiap signature menggunakan public key, menemukan tepat satu record sah, lalu mengambil release code untuk membentuk flag `signature_<code>`.

## 3. Initial Observation

- Public key berisi `n` dan `e`.
- Setiap record berisi `message` dan `signature` dalam hex.
- `digest_info_prefix_hex` dan `key_bytes` menjelaskan format encoded message.
- Beberapa pesan tampak mirip, tetapi release code-nya berbeda.

## 4. Hypothesis

Verifikasi signature tidak memakai private key. Untuk setiap record, hitung `em = pow(signature, e, n)` sebagai integer, ubah menjadi `key_bytes` byte big-endian, lalu bandingkan dengan blok PKCS#1 v1.5 yang dibentuk dari `SHA256(message)`.

## 5. Analysis

1. Baca `public_key`, `key_bytes`, `digest_info_prefix_hex`, dan daftar record.
2. Untuk setiap record:
   - Hitung `digest = SHA256(message.encode()).digest()`.
   - Bentuk `expected = 00 01 || FF...FF || 00 || digest_info_prefix || digest` sepanjang `key_bytes`.
   - Hitung `recovered = pow(int(signature, 16), e, n)` dan ubah ke `key_bytes` byte.
   - Bandingkan `recovered` dengan `expected`.
3. Hanya `msg-b` yang cocok, dengan pesan `change window approved: release-code: cedar-824`.
4. Ambil release code `cedar-824`, ganti tanda hubung dengan underscore, lalu bentuk flag.

## 6. Tools Used

- Python (`pow`, `hashlib.sha256`, `json`)
- Text editor
- Kalkulator modular (opsional)

## 7. Solution Explanation

Digital signature memakai private key untuk menandatangani dan public key untuk memverifikasi. Signature bukan enkripsi pesan untuk dibaca penerima, melainkan bukti integritas dan autentisitas. Record lain gagal karena signature dibuat untuk pesan berbeda, signature acak, atau pesan diubah setelah ditandatangani. Verifier memeriksa seluruh record dan mensyaratkan tepat satu yang valid.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/hard/cry-013-signature-under-suspicion/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Mengubah pesan, signature, atau public key akan membuat tidak ada record valid atau membuat record yang salah gagal.

## 9. Learning Points

- Digital signature berbeda dari enkripsi: verifikasi memakai public key.
- Perubahan sekecil apa pun pada pesan mengubah digest dan membatalkan signature.
- Verifikasi harus membandingkan seluruh struktur encoded message, bukan hanya sebagian.
