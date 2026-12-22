# Three Broken Pieces

## 1. Challenge Overview

Arsip ZIP pengganti bukti dikirim dalam tiga bagian byte mentah: `backup.zip.001`, `backup.zip.002`, dan `backup.zip.003`. Handover note menyatakan ketiganya adalah rentang berurutan dari satu arsip.

## 2. Objective

Merekonstruksi arsip, membaca README perhitungan dan ledger di dalamnya, lalu menghitung merchant dengan total SETTLED tertinggi beserta jumlah baris SETTLED.

## 3. Initial Observation

- Setiap bagian berukuran sekitar 219 byte dan tidak dapat dibuka sendiri.
- Bagian pertama kemungkinan diawali `PK\x03\x04`; bagian terakhir memuat end of central directory.
- Ada 12 baris transaksi di ledger; README menjelaskan hanya status `SETTLED` yang dihitung dan `REVERSED` diabaikan.

## 4. Hypothesis

Menggabungkan byte ketiga bagian sesuai urutan numerik akan menghasilkan satu arsip ZIP valid yang dapat dibuka dengan `zipfile`.

## 5. Analysis

1. Baca `backup.zip.001`, `.002`, `.003` berurutan lalu gabungkan.
2. Pastikan hasil dimulai dengan `PK\x03\x04` dan `zipfile.testzip()` tidak menemukan entri rusak.
3. Baca `README.txt` dan `ledger.csv`.
4. Hitung total per merchant hanya untuk status `SETTLED`:
   - Kopi Nusantara: 1250 + 900 + 1500 = 3650
   - Arunika Print: 480 + 320 + 610 + 390 = 1800
   - Sentosa Cloud: 2100 + 1400 + 800 + 1990 = 6290
5. Merchant tertinggi adalah Sentosa Cloud dengan total 6290. Jumlah baris SETTLED adalah 11 (satu baris Kopi Nusantara 750 berstatus REVERSED).
6. Nama merchant menjadi huruf kecil dengan spasi diganti tanda hubung, lalu susun `LKS{<merchant>_<total>_<jumlah-baris>}`.

## 6. Tools Used

- Python (`zipfile`, `csv`)
- `cat` / `copy /b`
- `unzip`

## 7. Solution Explanation

Split archive semacam ini tidak memakai header multi-volume; setiap bagian hanyalah potongan byte. Rekonstruksi harus mengikuti urutan numerik. Setelah arsip terbuka, perhitungan harus memfilter status sebelum agregasi; menjumlahkan semua baris tanpa filter akan memberi hasil salah. Verifier memverifikasi CRC arsip, jumlah baris, dan keunikan pemenang.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/medium/for-006-three-broken-pieces/solution/verify.py
```

Verifier menggabungkan ketiga bagian, membuka arsip, menghitung total SETTLED, dan mencetak flag. Exit code `0` berarti arsip valid dan perhitungan konsisten.

## 9. Learning Points

- File split dapat direkonstruksi dengan penggabungan byte berurutan.
- Data keuangan harus difilter berdasarkan status sebelum diagregasi.
- Verifikasi CRC arsip memastikan rekonstruksi tidak rusak.
