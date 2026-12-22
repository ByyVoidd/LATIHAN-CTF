# Whisper in the Query

## 1. Challenge Overview

`dns_http.pcap` diambil dari tap DNS dan HTTP pada VLAN 20 untuk host `10.20.8.15` sekitar 8 Oktober 2026 pukul 21:15 UTC. Host berkomunikasi dengan `sync-update.example` melalui DNS dan HTTP.

## 2. Objective

Mendecode dua label hex pada query DNS di bawah `telemetry.sync-update.example`, mengurutkannya berdasarkan label `p1`/`p2`, menemukan jawaban IPv4 untuk domain dasar, dan membaca header `X-Beacon` dari request HTTP.

## 3. Initial Observation

- Query DNS ke `sync-update.example` dijawab dengan `198.51.100.64`.
- Ada dua query yang tidak biasa:
  - `68696464656e.p1.telemetry.sync-update.example`
  - `626561636f6e.p2.telemetry.sync-update.example`
- Query `p2` terekam lebih dulu daripada `p1` (dengan DNS lain di antaranya), sehingga urutan capture tidak boleh dipakai langsung.
- Request HTTP: `GET /v1/checkin HTTP/1.1`, `Host: sync-update.example`, `X-Beacon: 7c1d`.

## 4. Hypothesis

Label paling kiri adalah encoding hex dari kata ASCII. `p1`/`p2` menunjukkan urutan bagian. Jawaban A untuk domain dasar memberikan IP C2, dan header `X-Beacon` adalah komponen terakhir.

## 5. Analysis

1. Parse paket UDP port 53. Ambil QNAME dari bagian question dan resource record A dari answer.
2. Cocokkan nama query dengan pola `^([0-9a-f]+)\.(p[12])\.telemetry\.sync-update\.example$`.
3. Decode hex:
   - `68696464656e` → `hidden` (p1)
   - `626561636f6e` → `beacon` (p2)
4. Cari nama query tepat `sync-update.example` dan ambil IPv4 answer → `198.51.100.64`.
5. Parse TCP stream yang berisi request HTTP ke host tersebut dan baca header `X-Beacon` → `7c1d`.
6. Susun `LKS{<part1>_<part2>_<ip>_<beacon>}` dalam huruf kecil.

## 6. Tools Used

- Python (`struct`, `socket`)
- Wireshark / `tshark`
- `xxd`

## 7. Solution Explanation

Kedua query membawa fragmen data yang harus disusun berdasarkan penanda `p1`/`p2`, bukan berdasarkan waktu paket. Jawaban IPv4 diambil dari answer untuk domain dasar, bukan dari subdomain telemetri. Header `X-Beacon` ada di request HTTP, bukan respons. Verifier mengurai DNS secara langsung dan mengelompokkan TCP stream per koneksi.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/hard/for-013-whisper-in-the-query/solution/verify.py
```

Verifier mem-parse DNS, mendecode label hex, mengambil IPv4 answer, membaca header X-Beacon dari request HTTP, dan mencetak flag. Exit code `0` berarti semua komponen ditemukan.

## 9. Learning Points

- Data dapat dieksfiltrasi lewat QNAME DNS yang tampak acak.
- Penanda pada label menentukan urutan rekonstruksi, bukan urutan waktu paket.
- Korelasi DNS dan HTTP memperkuat bukti komunikasi C2.
