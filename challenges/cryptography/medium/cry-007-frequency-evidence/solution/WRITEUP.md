# Frequency Evidence

## 1. Challenge Overview

`cipher.txt` berisi teks Inggris yang dienkripsi dengan monoalphabetic substitution. Spasi, tanda baca, dan digit tidak berubah, sehingga pola kata dan distribusi huruf tetap terlihat.

## 2. Objective

Memulihkan pemetaan substitusi melalui frequency analysis dan pola kata, kemudian mengambil vault phrase untuk membentuk flag.

## 3. Initial Observation

- Teks cukup panjang (ratusan huruf) dan berbahasa Inggris.
- Spasi serta tanda baca dipertahankan.
- Frasa `VAULT PHRASE IS ...` menjadi jangkar pola yang sangat khas.

## 4. Hypothesis

Huruf ciphertext dengan frekuensi tertinggi kemungkinan memetakan ke huruf umum bahasa Inggris seperti E, T, A, O, I, atau N. Kata pendek berulang dan pola `-` pada vault phrase dapat dipakai untuk menguji dan melengkapi pemetaan.

## 5. Analysis

1. Hitung frekuensi setiap huruf ciphertext.
2. Bandingkan dengan frekuensi umum bahasa Inggris dan gunakan kata umum seperti THE, AND, IS, OF.
3. Gunakan petunjuk `VAULT PHRASE` untuk menemukan deretan kata setelahnya.
4. Lengkapi pemetaan sampai seluruh kalimat dapat dibaca.
5. Vault phrase yang benar adalah `LANTERN-CEDAR-927`.
6. Kecilkan huruf dan ganti tanda hubung dengan underscore untuk membentuk flag `freq_<phrase>`.

## 6. Tools Used

- Python (`collections.Counter`, `str.translate`)
- Kertas dan pensil atau spreadsheet
- Text editor

## 7. Solution Explanation

Monoalphabetic substitution mempertahankan pola pengulangan huruf. Pada teks yang cukup panjang, frequency analysis dan pengenalan kata memberi cukup informasi untuk memulihkan pemetaan. Verifier memakai pemetaan terbalik untuk membaca ciphertext, lalu memvalidasi frasa vault. Dalam praktik, analis biasanya menggabungkan frekuensi, pola kata, dan konteks untuk menyelesaikan sisa ambiguitas.

## 8. Verification

```bash
.venv/Scripts/python challenges/cryptography/medium/cry-007-frequency-evidence/solution/verify.py
```

Verifier harus mencetak flag yang benar dengan kode keluar `0`. Ciphertext yang rusak atau tidak lagi memuat frasa vault akan ditolak.

## 9. Learning Points

- Frequency analysis efektif terhadap substitusi monoalfabetik pada teks panjang.
- Pola kata dan tanda baca adalah petunjuk penting dalam cryptanalysis klasik.
- Substitusi sederhana tidak memberikan keamanan modern meskipun alfabetnya diacak.
