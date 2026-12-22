# Strings in the Noise

## 1. Challenge Overview

Dump firmware `sensor_dump.bin` dari gateway sensor berisi header, noise biner, dan dua record teks yang di-XOR dengan kunci satu byte. Marker teks di dalam dump menunjukkan cara membaca record.

## 2. Objective

Menemukan kunci XOR, mem-parse kedua record sesuai format length-prefixed, mendecode payload, lalu menyusun flag dari kedua hasil decode.

## 3. Initial Observation

- File diawali `FWDMP01` dan berisi campuran teks ASCII serta byte acak.
- Teks `KEY=0x37` muncul di header.
- Readme menjelaskan marker `MARK-R1:` dan `MARK-R2:`; satu byte setelah marker adalah panjang payload.

## 4. Hypothesis

Kunci XOR adalah `0x37`. Jika format record dipahami, setiap payload dapat di-XOR dan hasilnya harus berupa teks ASCII yang dapat dicetak.

## 5. Analysis

1. Cari regex `KEY=0x([0-9A-Fa-f]{2})` → `0x37`.
2. Cari marker `MARK-R1:`; baca byte panjang `L`, lalu ambil `L` byte payload dan XOR dengan `0x37`:
   - `firmware`
3. Cari marker `MARK-R2:`; lakukan hal yang sama:
   - `v3`
4. Pastikan marker `END` ada, lalu susun flag `LKS{<R1>_<R2>}`.

## 6. Tools Used

- Python
- `xxd` atau `hexdump`
- `strings` (untuk petunjuk awal)

## 7. Solution Explanation

`strings` saja tidak cukup karena payload tidak tersimpan sebagai teks polos. Readme dump memberi spesifikasi parser: marker, satu byte panjang, lalu payload. XOR satu byte bersifat reversibel dengan kunci yang sama. Verifier memvalidasi magic `FWDMP01`, mengambil kunci, membaca kedua record, dan memastikan hasil decode seluruhnya ASCII.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/easy/for-004-strings-in-the-noise/solution/verify.py
```

Verifier mem-parse dump, mendecode kedua record, dan mencetak flag. Exit code `0` berarti kedua record ditemukan dan hasil XOR dapat dicetak.

## 9. Learning Points

- Analisis binary membutuhkan pemahaman struktur record, bukan hanya `strings`.
- XOR satu byte mudah dibalik selama kuncinya diketahui.
- Validasi hasil (printable ASCII, marker) membantu memastikan parser benar.
