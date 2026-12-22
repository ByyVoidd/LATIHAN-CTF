MAINTENANCE PAGE ARCHIVE
=======================

File app.py adalah modul halaman pemeliharaan versi lama.
Halaman publik tidak lagi menampilkan endpoint debug.

Catatan pengembang:
- build_flag() dipakai oleh endpoint /debug/banner sebelum endpoint dihapus.
- Jangan menaruh modul debug di folder publik pada deployment berikutnya.
