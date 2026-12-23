# Heap Records

## 1. Challenge Overview

`heap_records` adalah ELF64 x86-64 statis non-PIE stripped. `main` mengalokasikan tiga struct record, mengisi slot, membebaskan record kedua, lalu membaca `b->slot` setelah free. `win` mengurutkan potongan dari blob `PWN010HR`.

## 2. Objective

Mengikuti alur record heap, mendekode potongan yang tersebar, dan menyusun flag `LKS{pwn_<token>}`.

## 3. Initial Observation

- ELF64 x86-64 statis non-PIE, stripped.
- String `PWN-010 heap records loaded`, `heap records reassembled`, dan `record no longer accessible` ada.
- Blob `PWN010HR` sepanjang 40 byte dengan count 3 di offset 9.
- Setiap record memiliki slot, key, padding, dan empat byte terenkode.

## 4. Hypothesis

Record yang sudah di-free masih dibaca melalui pointer lama. Token tidak disimpan berurutan; ia dibagi ke tiga chunk empat byte dan disusun berdasarkan slot 0, 1, 2.

## 5. Analysis

1. Buka `main` dan identifikasi struct record serta siklus malloc/free.
2. Perhatikan akses `b->slot` setelah `free(b)` sebagai use-after-free.
3. Ekstrak `PWN010HR`: length di offset 8, count di offset 9, record mulai offset 12, checksum di offset 36..39.
4. Validasi FNV-1a atas 36 byte pertama dan pastikan count == 3.
5. Untuk setiap record: slot = record[0], key = record[1], encoded = record[4..7]; decode empat byte `encoded[j] ^ key`; tempatkan pada `chunks[slot]`.
6. Gabungkan chunks[0], chunks[1], chunks[2], ambil `length` byte pertama. Hasilnya token `heap_rec_408`.
7. Susun flag dengan format `LKS{pwn_<token>}`.

## 6. Tools Used

- objdump
- Ghidra
- GDB
- Python

## 7. Solution Explanation

Use-after-free terjadi saat pointer yang sudah dibebaskan tetap dipakai. Verifier memvalidasi ELF, checksum, keunikan slot, lalu merekonstruksi potongan record dan mendekodenya dengan kunci masing-masing.

## 8. Verification

```bash
.venv/Scripts/python challenges/pwn/medium/pwn-010-heap-records/solution/verify.py
```

Verifier mencetak flag dan keluar `0` hanya jika blob, jumlah record, slot, dan checksum valid.

## 9. Learning Points

- Setelah `free`, pointer tidak boleh dipakai lagi.
- Data heap dapat tersebar dan perlu diurutkan berdasarkan metadata record.
- Gunakan alokasi yang jelas kepemilikannya dan nolkan pointer setelah free.
