# Clockwork Alibi

## 1. Challenge Overview

Tiga sumber bukti mendeskripsikan sesi user `fajar`: `auth.log` (waktu lokal host WIB/UTC+7, tanpa tahun), `events_export.xml` (SystemTime UTC), dan `History` Chrome (WebKit time). Investigasi IR-2027-1104 meminta timeline yang sudah dinormalkan ke UTC.

## 2. Objective

Menemukan login SSH sukses fajar di `auth.log`, kunjungan halaman Vault export di `History`, dan proses `7z.exe` milik fajar di XML event, lalu menyusun ketiga timestamp UTC beserta nama user.

## 3. Initial Observation

- `auth.log`: `Nov 4 06:02:11 srv-ops sshd[820]: Accepted password for fajar from 10.20.1.15`. Tahun 2026 dan zona waktu WIB (UTC+7) menurut site note.
- `History` berisi baris `https://vault.internal.example/export`.
- `events_export.xml` berisi EventID 4688 dengan `SubjectUserName=fajar`, `NewProcessName=...7z.exe`, `CommandLine=7z.exe a -mx9 C:\Temp\ops.7z D:\Finance\*.xlsx`, dan `SystemTime=2026-11-03T23:09:22.000Z`.
- Ada event admin dan proses lain sebagai decoy.

## 4. Hypothesis

Semua sumber dapat dibandingkan setelah dikonversi ke UTC. `auth.log` perlu dikurangi 7 jam; `History` perlu dikonversi dari mikrodetik sejak 1601-01-01 UTC; XML sudah UTC sehingga tidak perlu pergeseran.

## 5. Analysis

1. `auth.log`: satu baris `Accepted ... for fajar` pada 2026-11-04 06:02:11 lokal. Kurangi 7 jam:
   - UTC = `2026-11-03T23:02:11Z` → `20261103T230211Z`
2. `History`: query URL yang mengandung `vault.internal.example/export`, ambil `visit_time`. Konversi:
   - UTC = `2026-11-03T23:05:48Z` → `20261103T230548Z`
3. `events_export.xml`: cari EventID 4688 dengan `SubjectUserName=fajar` dan CommandLine memuat `7z`:
   - `SystemTime` = `2026-11-03T23:09:22.000Z` → `20261103T230922Z`
4. Susun `LKS{<login>_<visit>_<process>_<user>}` dalam format `YYYYMMDDTHHMMSSZ`.

## 6. Tools Used

- Python (`re`, `sqlite3`, `datetime`, `xml.etree.ElementTree`)
- `grep`
- `sqlite3`

## 7. Solution Explanation

Kesalahan umum adalah membandingkan timestamp tanpa normalisasi zona waktu. Login 06:02 WIB terlihat "lebih lambat" dari proses 23:09 UTC jika tidak dikonversi, padahal sebenarnya terjadi lebih dulu. Chrome timestamp juga bukan Unix time. Verifier menormalkan ketiganya dan memastikan hanya satu login fajar, satu kunjungan Vault export, dan satu proses 7z fajar.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/expert/for-014-clockwork-alibi/solution/verify.py
```

Verifier membaca ketiga sumber, menormalkan timestamp ke UTC, dan mencetak flag. Exit code `0` berarti seluruh event ditemukan dan konsisten.

## 9. Learning Points

- Normalisasi zona waktu wajib sebelum merekonstruksi timeline.
- Format timestamp berbeda: syslog lokal, WebKit/Chrome, dan ISO-8601 UTC.
- Filter berdasarkan user dan jenis event mengurangi decoy dalam korelasi multi-sumber.
