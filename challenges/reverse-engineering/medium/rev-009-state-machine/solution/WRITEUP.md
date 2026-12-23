# State Machine

## 1. Challenge Overview

`fsm_runner` adalah ELF64 statis stripped yang menerima satu argumen. Program memulai di state `0`, mencari edge yang cocok dengan `(state, karakter)`, lalu berpindah state. Jika tidak ada edge yang cocok, input ditolak; jika state akhir adalah `14`, input diterima.

## 2. Objective

Merekonstruksi tabel transisi, menemukan jalur unik dari state awal ke state accept, dan membentuk flag `LKS{rev_<token>}`.

## 3. Initial Observation

- Blob `REV009FS` menyimpan 25 state, 20 edge aktif, start state `0`, dan accept state `14`.
- Setiap edge berukuran 4 byte: `from`, `to`, `ch`, dan padding.
- Terdapat edge decoy dari beberapa state menuju state 20-24 yang tidak memiliki jalur lanjutan ke accept.
- Panjang jalur penerima paling banyak 32 karakter sesuai kapasitas edge.

## 4. Hypothesis

FSM bersifat deterministik bila edge valid diikuti, dan edge decoy berakhir di state buntu. Dengan menelusuri semua jalur sederhana dari state 0 ke state 14, hanya satu jalur yang akan ditemukan.

## 5. Analysis

1. Temukan loop FSM di `main` melalui string `fsm: accepted` dan `fsm: rejected`.
2. Ekstrak blob `REV009FS`; validasi checksum FNV-1a lalu baca header dan `edge_count = 20`.
3. Bangun daftar edge `(from, to, ch)` dari offset 12 sampai 32 record.
4. Lakukan DFS/BFS dari state `0` menuju `14`, tanpa mengunjungi state yang sama dua kali. Edge ke state 20-24 akan berhenti sebagai buntu.
5. Jalur uniknya adalah `0 -> 1 -> 2 -> ... -> 14` dengan label karakter `state_route_64`.
6. Uji dengan binary lalu susun flag `LKS{rev_<token>}`.

## 6. Tools Used

- Ghidra
- objdump
- Python
- hex editor

## 7. Solution Explanation

Verifier memvalidasi blob, membaca header serta edge, lalu menjalankan pencarian jalur dari start ke accept. Verifier mensyaratkan tepat satu jalur penerima; jika ada lebih dari satu atau tidak ada, verifier gagal. Karakter pada jalur tersebut kemudian diubah menjadi flag.

## 8. Verification

```bash
.venv/Scripts/python challenges/reverse-engineering/medium/rev-009-state-machine/solution/verify.py
```

Verifier keluar dengan kode `0` dan mencetak flag hanya jika graph menghasilkan tepat satu jalur penerima. Artefak yang diubah dapat menghilangkan atau menggandakan jalur sehingga verifier gagal.

## 9. Learning Points

- Tabel transisi FSM dapat diselesaikan secara sistematis sebagai pencarian graph.
- Edge decoy perlu diabaikan berdasarkan tujuan akhirnya, bukan hanya dari keberadaan transisi.
- Program yang memproses input karakter demi karakter sering menyimpan state di variabel lokal tunggal.
