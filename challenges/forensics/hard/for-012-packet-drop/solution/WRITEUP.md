# Packet Drop

## 1. Challenge Overview

File `capture.pcap` berasal dari mirror DMZ dan menangkap traffic workstation inventaris `10.10.4.21`. Capture memuat DNS, dua percakapan HTTP biasa, dan satu upload multipart ke `drop.nusantaracloud.example` yang segmen TCP-nya terekam tidak berurutan.

## 2. Objective

Merekonstruksi TCP stream berdasarkan sequence number, menemukan upload multipart, mengambil stem nama file, dan mendecode field `note` yang disimpan dalam Base64.

## 3. Initial Observation

- DNS menunjukkan `drop.nusantaracloud.example` → `203.0.113.50`.
- Stream ke `198.51.100.90:80` adalah laporan JSON dan unduhan logo (decoy).
- Stream ke `203.0.113.50:8080` dari port klien 53155 berisi `POST /api/v2/sync`.
- Paket payload stream tersebut muncul dengan urutan rekaman acak: segmen sequence lebih tinggi tercatat lebih dulu.

## 4. Hypothesis

Jika semua segmen payload untuk satu arah koneksi dikelompokkan lalu diurutkan berdasarkan sequence number, payload akan membentuk request HTTP lengkap. Header `Content-Type` memberi boundary multipart; file dan field `note` dapat diambil dari part-part body.

## 5. Analysis

1. Parse PCAP (Ethernet/IPv4/TCP) dan kelompokkan segmen payload per `(src, dst, sport, dport)`.
2. Untuk setiap kelompok, urutkan berdasarkan sequence number. Isi celah sequence tidak ada; gabungkan payload.
3. Stream yang dimulai dengan `POST` dan memuat `multipart/form-data` adalah upload target.
4. Ambil boundary dari header `Content-Type`. Body multipart memiliki dua part:
   - `name="file"; filename="payroll_q3.csv"` → stem huruf kecil `payroll_q3`
   - `name="note"` berisi Base64 `dmF1bHQtnzc0MQ==` → decode menjadi `vault-7741`
5. Susun flag `LKS{<file-stem>_<decoded-note>}`.

## 6. Tools Used

- Python (`struct`, `socket`, `base64`)
- Wireshark (`Follow TCP Stream`)
- `tshark`

## 7. Solution Explanation

Mengikuti stream di Wireshark biasanya sudah melakukan reassembly, tetapi pada capture dengan segmen acak analis perlu memastikan diri bahwa reassembly memakai sequence number, bukan urutan frame. Setelah stream utuh, body multipart dapat diparse dengan boundary. File stem diambil tanpa ekstensi `.csv`, dan field `note` didecode dari Base64. Verifier memeriksa bahwa hanya ada satu upload multipart yang valid.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/hard/for-012-packet-drop/solution/verify.py
```

Verifier mem-parse PCAP, merekonstruksi segmen TCP per arah berdasarkan sequence number, mem-parse multipart, dan mencetak flag. Exit code `0` berarti stream berhasil direkonstruksi dan field ditemukan.

## 9. Learning Points

- Urutan frame di PCAP tidak selalu sama dengan urutan byte stream.
- Sequence number TCP diperlukan untuk reassembly yang benar.
- Body multipart dapat memuat file dan field tambahan yang ter-encode.
