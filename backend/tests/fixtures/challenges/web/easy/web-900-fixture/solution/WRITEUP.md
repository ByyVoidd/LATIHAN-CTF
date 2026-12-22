# Pembahasan: Fixture Header Rahasia

## Tujuan

Menemukan informasi yang disembunyikan pada header respons HTTP dan mendekodenya.

## Langkah

1. Baca file `artifact.txt`. Baris pertama adalah status line HTTP, lalu diikuti header dan body.
2. Perhatikan header non-standar `X-Lab-Clue`. Nilainya adalah teks Base64:
   `TEtTe2ZpeHR1cmVfb25seV9iYXNlNjRfZGVtb30=`.
3. Decode nilai tersebut, misalnya dengan `base64 -d` atau `base64.b64decode` di Python.
4. Hasil decode adalah flag yang dicetak oleh `solution/verify.py`.

## Catatan keamanan

Header kustom dapat membawa data internal yang tidak dimaksudkan untuk publik. Saat melakukan
pengujian aplikasi, periksa seluruh header respons dan jangan hanya bergantung pada body.

Flag tidak ditulis literal di pembahasan ini. Jalankan `python solution/verify.py` untuk
memperoleh nilai flag dari artefak.
