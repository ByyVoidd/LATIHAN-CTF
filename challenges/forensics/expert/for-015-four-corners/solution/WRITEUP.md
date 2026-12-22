# Four Corners

## 1. Challenge Overview

Empat artefak dari workstation `ws-ops-03` menggambarkan satu rantai intrusi kasus IR-5521: `auth.log`, `capture.pcap`, `report.docx`, dan `History`. Setiap artefak memuat decoy sehingga analis harus memakai referensi kasus yang konsisten.

## 2. Objective

Mengumpulkan empat komponen bukti: IP eksternal dengan minimal lima kegagalan SSH lalu sukses, stem tool yang diunduh pada GET dengan `X-Case-Ref: IR-5521`, akun `lastModifiedBy` dari `report.docx` yang `CaseRef=IR-5521`, dan token upload dari History setelah menghapus prefix `exfil-`.

## 3. Initial Observation

- `auth.log`: `198.51.100.23` memiliki enam `Failed password` untuk `analyst` pukul 03:10:02–03:11:33, lalu `Accepted password for analyst` pukul 03:12:44. `192.0.2.77` hanya satu kegagalan.
- `capture.pcap`: ada GET `/downloads/memdump_tool.zip` dengan `X-Case-Ref: IR-5521`; ada GET decoy `/downloads/status_report.pdf` dengan `X-Case-Ref: IR-1180`.
- `report.docx`: badan dokumen menyebut "Compiled by: Blue Team", tetapi `docProps/custom.xml` memuat `CaseRef=IR-5521` dan `docProps/core.xml` memuat `lastModifiedBy=r.hartono`.
- `History`: ada URL `upload.nusantaracloud.example/session?token=exfil-7741` dan URL portal dengan token `preview-0000` (decoy).

## 4. Hypothesis

Setiap komponen jawaban diambil dari artefak yang berbeda dan diikat oleh referensi kasus IR-5521. Encoded/decoy values di setiap sumber harus diabaikan.

## 5. Analysis

1. **Initial access IP** — parse `auth.log`, hitung kegagalan per IP sebelum `Accepted`. IP dengan >=5 kegagalan yang lalu sukses: `198.51.100.23` (user `analyst`).
2. **Downloaded tool** — parse `capture.pcap`, rekonstruksi TCP stream per arah, ambil request GET dengan header `X-Case-Ref` bernilai `IR-5521`: `/downloads/memdump_tool.zip` → stem huruf kecil `memdump_tool`.
3. **Document handler** — buka `report.docx` sebagai ZIP, baca `docProps/custom.xml` untuk memastikan `CaseRef=IR-5521`, lalu ambil `lastModifiedBy` dari `docProps/core.xml`: `r.hartono` (bukan teks `Blue Team`).
4. **Upload token** — query tabel `urls` di `History`, saring host tepat `upload.nusantaracloud.example`, ambil parameter `token`, buang prefix `exfil-` → `7741`.
5. Susun `LKS{<ip>_<tool>_<handler>_<token>}`.

## 6. Tools Used

- Python (`re`, `struct`, `zipfile`, `sqlite3`, `xml.etree.ElementTree`)
- Wireshark / `tshark`
- `sqlite3`

## 7. Solution Explanation

Challenge ini menguji konsistensi korelasi lintas artefak. Semua decoy dirancang untuk lolos jika analis hanya memakai satu artefak tanpa membaca referensi kasus: admin/user lain di auth.log, GET dengan referensi kasus berbeda, teks "Blue Team" di dokumen, dan URL portal dengan token preview. Verifier menerapkan filter yang sama secara independen pada setiap artefak lalu memastikan masing-masing hanya menghasilkan satu nilai.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/expert/for-015-four-corners/solution/verify.py
```

Verifier membaca keempat artefak, mengekstrak komponen yang cocok dengan IR-5521, dan mencetak flag. Exit code `0` berarti seluruh komponen ditemukan.

## 9. Learning Points

- Investigasi nyata menggabungkan bukti log, jaringan, dokumen, dan browser.
- Referensi kasus membantu menyaring decoy lintas sumber.
- Metadata dokumen dan riwayat browser sama pentingnya dengan log server.
