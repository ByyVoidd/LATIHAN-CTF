# One Byte Off

## 1. Challenge Overview

Bundle konfigurasi berisi empat file `.conf` dan `manifest.sha256`. Triage note menyatakan tepat satu file sudah berubah sejak manifest ditandatangani. Tugas analis adalah menemukan file itu melalui verifikasi SHA-256.

## 2. Objective

Menghitung ulang SHA-256 setiap file yang terdaftar di manifest, menemukan satu mismatch, lalu menyusun flag dari nama file tanpa ekstensi dan delapan karakter pertama hash yang tercatat di manifest.

## 3. Initial Observation

- Manifest memuat empat baris dengan format `<hash>  bundle/<nama>.conf`.
- Ada empat file di `public/bundle/`: `allowlist.conf`, `collector.conf`, `retention.conf`, `transport.conf`.
- `collector.conf` memuat baris tambahan `shadow_endpoint = 203.0.113.88:9001` yang mencurigakan.

## 4. Hypothesis

Hash di manifest dihitung dari isi asli sebelum penyalinan. Dengan menghitung SHA-256 setiap file saat ini dan membandingkannya dengan manifest, hanya satu file yang akan berbeda.

## 5. Analysis

1. Parse setiap baris manifest: 64 digit hex dan path relatif terhadap `public/`.
2. Pilih path aman di bawah `public/`, pastikan file ada.
3. Hitung `hashlib.sha256(file.read_bytes()).hexdigest()` untuk setiap entri.
4. Bandingkan dengan hash manifest:
   - `bundle/collector.conf` tidak cocok.
   - Tiga file lainnya cocok.
5. Ambil stem `collector` dan delapan karakter pertama hash manifest untuk entri tersebut (`8445863a`), lalu susun `LKS{<stem>_<prefix>}`.

## 6. Tools Used

- Python (`hashlib`)
- `sha256sum`
- `certutil` (Windows)

## 7. Solution Explanation

Verifikasi integritas harus memakai hash yang diharapkan dari sumber tepercaya (manifest), bukan hash file yang sudah dimodifikasi. Perubahan pada `collector.conf` menambahkan endpoint pengiriman cadangan, indikasi potensi eksfiltrasi. Verifier memastikan tepat satu mismatch dan bahwa path manifest tidak keluar dari folder `public/`.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/easy/for-005-one-byte-off/solution/verify.py
```

Verifier menghitung SHA-256 semua entri manifest dan mencetak flag dari satu-satunya file yang mismatch. Exit code `0` berarti jumlah mismatch tepat satu.

## 9. Learning Points

- Manifest hash memungkinkan deteksi perubahan file.
- Hash yang dicatat sebelum perubahan berbeda dari hash file yang sudah dimodifikasi.
- Integritas konfigurasi penting untuk mendeteksi backdoor atau endpoint tak sah.
