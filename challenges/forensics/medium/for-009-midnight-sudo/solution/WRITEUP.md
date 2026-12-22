# Midnight Sudo

## 1. Challenge Overview

Dua log Linux dari host `srv-app02` mencakup jendela 18 Juli 2026 pukul 00:00–00:15: `auth.log` mencatat autentikasi SSH dan `syslog` mencatat aktivitas sistem termasuk `sudo` serta `useradd`.

## 2. Objective

Mengikuti rantai dari IP eksternal yang menghasilkan banyak kegagalan password SSH lalu berhasil login, mengambil user yang berhasil login, dan menemukan akun baru yang dibuat setelahnya melalui `sudo useradd`.

## 3. Initial Observation

- IP `203.0.113.47` melakukan delapan percobaan gagal dengan beberapa user (`backup`, `deploy`, `ops`) antara 00:02:11 dan 00:04:41.
- Pada 00:05:42, `Accepted password for deploy from 203.0.113.47`.
- `syslog` mencatat `sudo: deploy ... COMMAND=/usr/sbin/useradd -m -s /bin/bash svc-backup` pada 00:06:10.
- Ada aktivitas lain sebagai decoy: `admin` dari `198.51.100.23` login dengan publickey lalu membuat user `monitor`; IP `192.0.2.60` hanya tiga kali gagal.

## 4. Hypothesis

Pola spike kegagalan diikuti satu login sukses menunjukkan akun `deploy` berhasil dikompromikan dan dipakai untuk membuat akun persistensi `svc-backup`.

## 5. Analysis

1. Parse `auth.log` untuk baris `Failed password` dan `Accepted password/publickey`.
2. Hitung kegagalan per IP sampai titik login sukses. IP dengan minimal lima kegagalan lalu sukses adalah `203.0.113.47`; user yang berhasil login adalah `deploy`.
3. Di `syslog`, cari baris `sudo` milik `deploy` yang menjalankan `/usr/sbin/useradd`, lalu cocokkan timestamp dengan baris `useradd: new user: name=...`.
4. Akun baru pertama setelah login tersebut adalah `svc-backup` (00:06:12).
5. Susun `LKS{<attacker-ip>_<compromised-user>_<created-account>}`.

## 6. Tools Used

- Python (`re`, `collections.Counter`, `datetime`)
- `grep`, `awk`
- Text editor

## 7. Solution Explanation

Korelasi waktu dan user penting untuk membedakan serangan dari aktivitas admin sah. IP penyerang ditentukan dari jumlah kegagalan sebelum login berhasil; user yang dikompromikan diambil dari baris `Accepted`; akun persistensi diambil dari `useradd` tepat setelah `sudo` yang dijalankan user tersebut. Verifier memastikan ada pola `sudo useradd` dari user yang dikompromikan dan mengambil akun baru pertama setelah waktu login.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/medium/for-009-midnight-sudo/solution/verify.py
```

Verifier mem-parse kedua log, mengikuti rantai kegagalan → login → `sudo useradd` → akun baru, lalu mencetak flag. Exit code `0` berarti seluruh rantai bukti ditemukan.

## 9. Learning Points

- `auth.log` dan `syslog` perlu dikorelasikan melalui user dan timestamp.
- Banyak kegagalan password yang diikuti login sukses merupakan indikasi brute force berhasil.
- `useradd` setelah login mencurigakan dapat menandakan akun persistensi.
