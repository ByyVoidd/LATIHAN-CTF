# The Report That Wasn't

## 1. Challenge Overview

Dokumen `incident_report.docx` mengklaim disusun oleh "Blue Team" dan diterbitkan 2 September 2026. Request note meminta analis memeriksa metadata paket Office di `docProps/core.xml` dan `docProps/custom.xml`.

## 2. Objective

Membaca creator sebenarnya, tanggal `created` dalam UTC, dan `SourceTicket` dari properti dokumen, lalu menyusun flag.

## 3. Initial Observation

- DOCX adalah arsip ZIP berisi XML, bukan format biner tunggal.
- Badan dokumen memuat teks "Prepared by: Blue Team" dan "Issued: 2 September 2026".
- Request note menegaskan teks tampilan dapat diketik manual, sedangkan metadata yang harus dipercaya.

## 4. Hypothesis

Properti paket akan menunjukkan creator dan tanggal pembuatan yang berbeda dari klaim di badan dokumen. `docProps/custom.xml` akan memuat properti kustom `SourceTicket`.

## 5. Analysis

1. Buka DOCX sebagai ZIP dan pastikan part wajib ada (`[Content_Types].xml`, `_rels/.rels`, `word/document.xml`, `docProps/core.xml`, `docProps/app.xml`, `docProps/custom.xml`).
2. Parse `docProps/core.xml`:
   - `creator` = `m.kusuma`
   - `created` = `2026-08-29T02:14:00Z`
   - `lastModifiedBy` = `m.kusuma`
3. Parse `docProps/custom.xml`, cari properti bernama `SourceTicket` → `IR-2291`.
4. Ambil tanggal UTC `20260829` dari `created`, lalu susun `LKS{<creator>_<tanggal>_<SourceTicket>}`.

## 6. Tools Used

- Python (`zipfile`, `xml.etree.ElementTree`)
- `unzip`
- Text editor / XML viewer

## 7. Solution Explanation

Metadata OOXML disimpan di part terpisah dan tidak terlihat saat dokumen dibuka di word processor. Creator dan tanggal created menunjukkan dokumen dibuat lebih awal daripada klaim penerbitan, dan badan dokumen hanya berisi label yang diketik manual. Verifier juga memastikan teks "Blue Team" masih ada tetapi creator metadata berbeda, sehingga solusi tidak boleh berhenti di teks tampilan.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/medium/for-007-report-that-wasnt/solution/verify.py
```

Verifier membuka paket DOCX, membaca core dan custom properties, lalu mencetak flag. Exit code `0` berarti semua metadata yang diminta ditemukan dan cocok dengan aturan.

## 9. Learning Points

- DOCX adalah paket ZIP berisi XML yang dapat diperiksa langsung.
- Metadata paket dapat berbeda dari teks yang terlihat di dokumen.
- Tanggal dan penulis metadata berguna untuk verifikasi keaslian dokumen.
