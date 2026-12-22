# Last Tab Open

## 1. Challenge Overview

File `History` adalah database SQLite berformat Chrome History dari profil Rina di workstation WS-FIN-07. Data menunjukkan unduhan script PowerShell tak lama setelah pencarian web.

## 2. Objective

Menemukan unduhan `.ps1` yang selesai, mengambil host dari `tab_url` dan waktu mulai unduhan dalam UTC, lalu mencocokkan istilah pencarian terakhir sebelum unduhan dimulai.

## 3. Initial Observation

- Tabel yang tersedia antara lain `urls`, `visits`, `keyword_search_terms`, `downloads`, dan `downloads_url_chains`.
- Ada dua baris di `downloads`: `q3_summary.pdf` (decoy) dan `export.ps1`.
- Tabel `keyword_search_terms` berisi beberapa istilah pencarian, termasuk decoy `invoice template` dan `how to clear browsing history`.

## 4. Hypothesis

Unduhan script adalah baris dengan `target_path` berakhiran `.ps1` dan `state=1` (complete). Waktu `start_time` dalam format WebKit/Chrome adalah mikrodetik sejak 1601-01-01 UTC. Pencarian yang relevan adalah `max(visit_time)` pada tabel `visits` yang nilainya `<= start_time` unduhan.

## 5. Analysis

1. Buka `History` dengan `sqlite3` mode read-only.
2. Query `downloads` untuk `state=1` dan `target_path` berakhiran `.ps1`:
   - `target_path` = `C:\Users\Rina\Downloads\export.ps1`
   - `tab_url` = `https://files.nusantaracloud.example/shared/9f3a/export.ps1`
   - `mime_type` = `application/octet-stream`
   - `start_time` = 13413209433000000 (mikrodetik WebKit)
3. Konversi `start_time`: `1601-01-01T00:00:00Z + start_time µs` = `2026-09-21T22:10:33Z`.
4. Host dari `tab_url` adalah `files.nusantaracloud.example`.
5. Join `keyword_search_terms.url_id = urls.id` dan `visits.url = urls.id`, pilih `visit_time <= start_time` terbesar:
   - term `payroll backup script`, visit_time `2026-09-21T22:09:20Z`.
6. Normalisasi term menjadi `payroll_backup_script`, format waktu `20260921T221033Z`, lalu susun `LKS{<term>_<host>_<waktu>}`.

## 6. Tools Used

- `sqlite3` CLI atau Python `sqlite3`
- DB Browser for SQLite
- Python (`datetime`)

## 7. Solution Explanation

Chrome menyimpan timestamp sebagai mikrodetik sejak 1601, bukan Unix epoch. Unduhan PDF adalah decoy karena MIME dan ekstensinya berbeda. Pencarian `how to clear browsing history` terjadi setelah unduhan sehingga tidak boleh dipilih; aturan brief meminta visit terakhir pada atau sebelum `start_time`. Verifier memvalidasi state, MIME, urutan waktu, dan keunikan unduhan `.ps1`.

## 8. Verification

```bash
.venv/Scripts/python challenges/forensics/hard/for-011-last-tab-open/solution/verify.py
```

Verifier membuka database, memilih unduhan `.ps1`, mengkorelasikan pencarian, mengonversi timestamp, dan mencetak flag. Exit code `0` berarti seluruh korelasi terpenuhi.

## 9. Learning Points

- History Chrome dapat dianalisis langsung dengan SQLite.
- Timestamp WebKit harus dikonversi dari epoch 1601-01-01 UTC.
- Korelasi antar tabel membantu membangun urutan pencarian dan unduhan.
