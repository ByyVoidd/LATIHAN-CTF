# Local Development — LKS CTF Training Lab 2027 (Windows)

Dokumen ini menjelaskan arsitektur lokal yang sudah ada, konfigurasi, cara menjalankan backend/frontend melalui localhost di Windows, health check, pengujian, dan batasan Docker. Tidak ada aplikasi yang dibangun ulang; script di folder `scripts/` hanya membungkus entry point yang sudah ada.

Dokumen ini tidak memuat secret. Jangan menyalin isi `.env`, database lokal, cookie sesi, atau password ke dalam dokumen, issue, maupun commit.

## 1. Arsitektur lokal yang ada

| Komponen | Lokasi / entry point | Perilaku lokal |
|---|---|---|
| Frontend | `frontend/package.json`, `frontend/index.html`, `frontend/src/main.tsx` | React 19 + TypeScript + Vite 7. `npm run dev` menjalankan Vite di `127.0.0.1:5173` dengan `strictPort`; browser membuka `http://localhost:5173`. |
| Proxy API frontend | `frontend/vite.config.ts` | Request browser ke `/api` di-proxy oleh Vite ke `http://127.0.0.1:8001`. `VITE_API_BASE` default kosong sehingga browser memakai origin frontend. |
| Backend | `backend/app/main.py` → `backend/app/factory.py` (`create_app`) | FastAPI dengan seluruh router di bawah prefix `/api`. Entry point Uvicorn yang benar: `app.main:app` dengan `--app-dir backend`. |
| Konfigurasi | `backend/app/core/config.py`, `.env` (tidak di-commit) | `pydantic-settings` membaca `.env` di root proyek dan environment variable. Validasi menolak secret `CHANGE_ME`/terlalu pendek, `LAB_BIND_HOST` selain `127.0.0.1`, dan origin yang tidak diizinkan. |
| Database | `backend/app/db/session.py`, `DATABASE_URL` | SQLite lokal `data/ctf.db` dengan foreign key, WAL, busy timeout, dan pool SQLAlchemy. Database tidak di-commit. |
| Migrasi | `backend/migrations/`, `backend/alembic.ini`, `scripts/migrate.py` | Alembic `upgrade head`; revisi awal `2fe8a340e3b6`. |
| Seeding | `scripts/seed_db.py` | Seed per kategori (`--category`) bersifat idempoten dan mempertahankan progres pengguna. |
| Autentikasi | `backend/app/api/auth.py`, `backend/app/services/auth_service.py`, `backend/app/core/security.py` | Register/login/logout/me; password Argon2id; cookie sesi `lks_session` (`HttpOnly`, `SameSite=Lax`, `Secure` hanya jika origin HTTPS); token sesi di-hash HMAC; flag di database hanya HMAC-SHA256 dengan `FLAG_PEPPER`. |
| CORS / Origin | `backend/app/factory.py` | Hanya origin di `FRONTEND_ORIGIN` yang diizinkan untuk request non-GET/HEAD/OPTIONS; CORS credentials aktif untuk origin tersebut. |
| Lab manager | `scripts/lab_manager.py`, `challenges/**/lab/compose.yml` | Mengelola 10 service lab Web berbasis Docker Compose; bind publish hanya ke `127.0.0.1`; hanya dijalankan jika Docker CLI + daemon tersedia. |
| Startup Windows | `scripts/start-backend.ps1`, `scripts/start-frontend.ps1`, `scripts/start-platform.ps1`, `scripts/stop-platform.ps1`, `scripts/health-check.ps1`, `scripts/health_check.py` | Script lokal yang memeriksa dependency, port, konfigurasi, database, dan kesehatan platform. |

### Alur request lokal

1. Browser membuka `http://localhost:5173`.
2. Frontend memanggil `/api/...` pada origin yang sama.
3. Vite mem-proxy `/api` ke FastAPI di `http://127.0.0.1:8001`.
4. Backend memvalidasi origin, membaca/menulis SQLite `data/ctf.db`, dan mengembalikan JSON atau file publik.
5. Cookie sesi disimpan untuk host `localhost` dan dikirim kembali ke `/api` melalui proxy.

Gunakan selalu alamat browser `http://localhost:5173`, bukan `http://127.0.0.1:5173` atau IP LAN, agar origin, CORS, dan cookie konsisten dengan `FRONTEND_ORIGIN`.

## 2. Prasyarat

- Windows dengan PowerShell 5.1 atau lebih baru.
- Python 3.12 (terverifikasi 3.12.10) dan `py` launcher.
- Node.js dan npm (terverifikasi Node 26.5.1, npm 12.2.0; gunakan Node LTS yang didukung Vite 7).
- Git (opsional untuk menjalankan platform; wajib untuk pengembangan berversi).
- Docker Desktop/Engine + Docker Compose **hanya jika** ingin menjalankan 10 lab layanan Web. Challenge lain serta seluruh fitur inti platform tetap berjalan tanpa Docker.
- Google Chrome hanya diperlukan untuk E2E Playwright (`npm run test:e2e`), bukan untuk menjalankan platform.

## 3. Initial setup

Jalankan dari root proyek:

```powershell
# 1. Virtual environment Python (sudah tersedia di workspace ini)
py -3.12 -m venv .venv

# 2. Dependency backend + dev
.\.venv\Scripts\python.exe -m pip install -e ".\backend[dev]"

# 3. Dependency frontend
Set-Location .\frontend
npm ci
Set-Location ..
```

Jika `.venv`, `frontend\node_modules`, dan `.env` sudah ada, langkah instalasi tidak perlu diulang. Script startup akan memeriksa keberadaan dependency sebelum menjalankan layanan.

## 4. Environment configuration

File `.env` berada di root proyek, **tidak di-commit** (sudah ada di `.gitignore`). Salin dari `.env.example` bila belum ada:

```powershell
Copy-Item .env.example .env
```

Variabel yang diperlukan (nilai contoh di `.env.example`; jangan menyalin nilai secret ke dokumen):

| Variabel | Keterangan |
|---|---|
| `APP_ENV` | `development` untuk lokal. `test` dipakai test suite; `production` menonaktifkan `/docs` dan `/openapi.json`. |
| `APP_NAME` | Nama aplikasi yang ditampilkan API. |
| `APP_HOST`, `APP_PORT` | Harus `127.0.0.1` dan `8001` agar cocok dengan proxy Vite. Script backend menolak nilai lain. |
| `FRONTEND_ORIGIN` | Harus origin frontend lokal, default `http://localhost:5173`. Dipakai untuk CORS dan pengecekan origin request mutasi. |
| `ALLOW_REGISTRATION` | `true` untuk latihan lokal; matikan pada deployment yang lebih ketat. |
| `DATABASE_URL` | Default `sqlite:///./data/ctf.db`; path relatif dihitung dari root proyek. |
| `SESSION_SECRET` | Secret lokal acak minimal 32 karakter, berbeda dari `FLAG_PEPPER`. Dipakai untuk hash token sesi. |
| `FLAG_PEPPER` | Secret lokal acak minimal 32 karakter, berbeda dari `SESSION_SECRET`. Dipakai HMAC flag. |
| `SESSION_TTL_HOURS` | Umur sesi login (default 24 jam). |
| `SUBMISSION_RATE_LIMIT`, `SUBMISSION_RATE_WINDOW_SECONDS` | Batas submit flag (default 10 per 60 detik). |
| `CHALLENGE_ROOT` | Default `challenges` relatif terhadap root proyek. |
| `LAB_BIND_HOST` | Harus `127.0.0.1`; backend menolak nilai lain agar lab tidak terbuka ke jaringan publik. |
| `LAB_NETWORK_NAME` | Nama jaringan internal lab Docker (default `lks-lab-internal`). |
| `VITE_API_BASE` (opsional, frontend) | Default kosong; frontend memakai proxy `/api` Vite. Jangan diisi URL lain pada mode dev ini. |

Membuat nilai acak lokal (jalankan di terminal, tempel hasilnya ke `.env`, jangan dibagikan):

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Jalankan dua kali dan gunakan dua hasil berbeda untuk `SESSION_SECRET` dan `FLAG_PEPPER`.

Catatan operasional:

- Backend menolak start bila secret masih mengandung `CHANGE_ME`, kurang dari 32 karakter, atau `SESSION_SECRET == FLAG_PEPPER`.
- Jangan mengganti `FLAG_PEPPER` setelah database di-seed tanpa melakukan seed ulang seluruh challenge; HMAC flag lama akan tidak cocok.
- Script startup dan health check tidak pernah mencetak nilai secret dari `.env`.

## 5. Database setup

Jalankan dari root proyek:

```powershell
# Migrasi skema ke revisi terbaru (aman dan idempoten)
.\.venv\Scripts\python.exe scripts\migrate.py

# Seed katalog per kategori (katalog OSINT belum ada pada fase ini)
.\.venv\Scripts\python.exe scripts\seed_db.py --category web
.\.venv\Scripts\python.exe scripts\seed_db.py --category forensics
.\.venv\Scripts\python.exe scripts\seed_db.py --category cryptography
.\.venv\Scripts\python.exe scripts\seed_db.py --category reverse
.\.venv\Scripts\python.exe scripts\seed_db.py --category pwn
```

Perilaku yang sudah terverifikasi:

- `migrate.py` membuat/menaikkan skema SQLite dan mencetak `Migrasi database selesai.`
- `seed_db.py --category <kategori>` hanya menyentuh kategori tersebut; alias `reverse` di-resolve ke `reverse-engineering`.
- Seed ulang bersifat idempoten: tidak membuat ID duplikat dan memperbarui metadata tanpa menghapus user, solve, attempt, hint unlock, atau challenge kategori lain.
- Database demo saat ini berisi 75 challenge aktif (15 per kategori Web, Forensics, Cryptography, Reverse Engineering, Pwn), 229 hint, 105 file, 2 user, 2 solve, 4 attempt, dan 4 hint unlock; total baris challenge 76 termasuk fixture lama.
- Database sengaja di-ignore Git (`data/`, `*.db`). Jangan commit file database.

## 6. Menjalankan backend

### Foreground (terminal sendiri)

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-backend.ps1
```

Setara dengan perintah manual:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8001
```

Gunakan `-Reload` bila ingin auto-reload saat pengembangan:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-backend.ps1 -Reload
```

### Background (dipakai oleh `start-platform.ps1`)

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-backend.ps1 -Background
```

Script backend:

- memeriksa `.venv`, dependency, `.env`, validasi konfigurasi, dan database sudah dimigrasi/ter-seed;
- menolak start bila port 8001 dipakai proses lain; bila backend proyek sudah sehat, melaporkan sudah berjalan tanpa membuat proses ganda;
- pada mode background menulis PID ke `tmp\local\backend.pid` dan log ke `tmp\local\logs\backend.out.log` serta `backend.err.log`;
- menunggu `/api/health` merespons `status=ok` maksimal 30 detik dan menampilkan error yang jelas jika gagal.

## 7. Menjalankan frontend

### Foreground (terminal sendiri)

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-frontend.ps1
```

Setara dengan:

```powershell
Set-Location .\frontend
npm run dev
```

Vite membaca `frontend/vite.config.ts`: host `127.0.0.1`, port `5173`, `strictPort: true`, proxy `/api` ke `http://127.0.0.1:8001`. Buka frontend di browser melalui `http://localhost:5173`.

### Background

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-frontend.ps1 -Background
```

Script frontend memeriksa `node_modules`, `node_modules\vite\bin\vite.js`, `npm.cmd`, dan `node.exe`; menolak start bila port 5173 dipakai proses lain; bila frontend proyek sudah siap, melaporkan sudah berjalan; pada mode background menulis PID ke `tmp\local\frontend.pid` dan log ke `tmp\local\logs\frontend.out.log` serta `frontend.err.log`.

## 8. Menjalankan seluruh platform

Dari root proyek:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-platform.ps1
```

Urutan yang dilakukan:

1. Menjalankan `scripts\start-backend.ps1 -Background`.
2. Menjalankan `scripts\start-frontend.ps1 -Background`.
3. Menjalankan `scripts\health-check.ps1` (default dengan `--deep`).
4. Menampilkan URL akses, lokasi log, dan perintah stop.

Script aman dijalankan ulang: jika backend/frontend sudah berjalan dan sehat, script tidak membuat instance duplikat. Script tidak menjalankan migrasi destruktif, tidak menghapus database, dan tidak mencetak secret.

### Health check manual

```powershell
# Pemeriksaan lengkap: live + smoke test API dengan database sementara
powershell -ExecutionPolicy Bypass -File .\scripts\health-check.ps1

# Hanya pemeriksaan live/read-only (tanpa deep smoke)
powershell -ExecutionPolicy Bypass -File .\scripts\health-check.ps1 -Quick

# Jadikan Docker tidak tersedia sebagai kegagalan
powershell -ExecutionPolicy Bypass -File .\scripts\health-check.ps1 -RequireDocker

# URL kustom bila diperlukan
powershell -ExecutionPolicy Bypass -File .\scripts\health-check.ps1 -BackendUrl http://127.0.0.1:8001 -FrontendUrl http://127.0.0.1:5173
```

Pemeriksaan yang dilakukan `health_check.py`:

- **Database SQLite:** file ada, `PRAGMA quick_check=ok`, tabel inti ada, revisi Alembic terisi, challenge aktif > 0.
- **Backend:** `/api/health` HTTP 200, `status=ok`, `database=ok`, jumlah challenge aktif sama dengan database langsung.
- **Meta/kategori:** `/api/meta` HTTP 200 dan enam kategori terdaftar.
- **Katalog:** `/api/challenges?limit=50` HTTP 200, total sesuai health, ID unik, tidak memuat `flag`, `flag_hmac`, atau `writeup_md`.
- **Detail dan file:** detail challenge, metadata file, download `application/octet-stream` berisi byte publik.
- **Autentikasi live:** `/api/auth/me` guest mengembalikan `null`; submit tanpa sesi ditolak `401 AUTH_REQUIRED`.
- **Scoreboard:** `/api/scoreboard` HTTP 200 dan `entries` berupa list.
- **Frontend:** halaman HTML dengan elemen root React; proxy Vite `/api/health` berhasil menjangkau backend.
- **Lab manager/Docker:** CLI Docker, daemon, plugin Compose, keberadaan `scripts/lab_manager.py`, dan jumlah `compose.yml` layanan. Docker tidak tersedia dilaporkan sebagai `WARN` (kecuali `-RequireDocker`).
- **Deep smoke (`--deep`, default pada `health-check.ps1`):** menjalankan FastAPI in-process dengan SQLite sementara dan seed kategori Pwn: register + cookie, sesi login, listing, detail, hint, download file, submit salah, submit benar, review setelah solved, scoreboard, logout, login ulang. Database `data/ctf.db` tidak disentuh dan script tidak mencetak password atau flag.

Exit code `0` berarti tidak ada pemeriksaan yang `FAIL`; peringatan Docker tetap dilaporkan apa adanya.

## 9. Menghentikan platform

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\stop-platform.ps1
```

Perilaku:

- Membaca PID yang dicatat di `tmp\local\backend.pid` dan `frontend.pid`, memverifikasi proses masih milik proyek (path proyek di command line, atau endpoint `/api/health` mengembalikan aplikasi yang sama, atau halaman HTML memuat judul proyek), lalu menghentikan pohon prosesnya.
- Mendeteksi listener port 8001/5173 yang command line-nya cocok dengan backend/frontend proyek **dan** endpoint-nya teridentifikasi sebagai platform ini (misalnya proses foreground manual), dan hanya menghentikan proses tersebut.
- Tidak menghentikan proses lain yang kebetulan memakai port; menampilkan `WARN` dan memeriksa apakah port benar-benar bebas.
- Menghapus file PID; log di `tmp\local\logs` tetap disimpan.
- Tidak menghapus database atau file challenge.
- Opsi `-IncludeLabs` menjalankan `scripts\lab_manager.py stop all` jika Docker CLI + daemon tersedia; jika tidak, hanya memberi peringatan.

## 10. URL lokal

| Layanan | URL |
|---|---|
| Frontend | `http://localhost:5173` |
| Backend root | `http://127.0.0.1:8001/` |
| Health API | `http://127.0.0.1:8001/api/health` |
| Health via proxy Vite | `http://localhost:5173/api/health` |
| Meta API | `http://127.0.0.1:8001/api/meta` |
| Daftar challenge | `http://127.0.0.1:8001/api/challenges` |
| Swagger UI (hanya non-production) | `http://127.0.0.1:8001/docs` |

Jangan mengubah bind ke `0.0.0.0`, jangan memasang port forwarding publik, tunnel, atau reverse proxy publik untuk lingkungan lokal ini.

## 11. Docker requirements dan lab Web

- Hanya **10 layanan lab Web** yang membutuhkan Docker: `WEB-006` sampai `WEB-015` (`lab.type: service` dengan `lab/compose.yml`). Lima challenge Web (`WEB-001`–`WEB-005`), seluruh Forensics, Cryptography, Reverse Engineering, dan Pwn adalah challenge statis/offline (`lab.type: none`) dan tetap dapat dikerjakan tanpa Docker.
- Docker Desktop/Engine harus menyediakan `docker` CLI, daemon yang berjalan, dan plugin `docker compose`.
- Pada lingkungan validasi ini daemon Docker tidak tersedia (`npipe:////./pipe/dockerDesktopLinuxEngine` gagal dihubungi; WSL tidak memiliki `docker`). Karena itu 10 lab Web tidak dapat dijalankan/diuji aktual pada sesi ini; challenge non-lab tetap berjalan normal dan health check melaporkan `WARN` Docker.
- Bila Docker tersedia:

```powershell
# Status semua lab (hanya challenge lab.type service)
.\.venv\Scripts\python.exe scripts\lab_manager.py status all

# Menjalankan satu atau semua lab
.\.venv\Scripts\python.exe scripts\lab_manager.py start WEB-006
.\.venv\Scripts\python.exe scripts\lab_manager.py start all

# Cek kesehatan container + target HTTP loopback
.\.venv\Scripts\python.exe scripts\lab_manager.py check all

# Log dan stop
.\.venv\Scripts\python.exe scripts\lab_manager.py logs WEB-014 --tail 100
.\.venv\Scripts\python.exe scripts\lab_manager.py stop all
```

Isolasi lab yang sudah dirancang tetap dipertahankan: jaringan internal tanpa internet, container rentan `read_only` bila memungkinkan, `cap_drop: ALL`, `no-new-privileges`, batas CPU/memory/PID, non-root, tanpa Docker socket/host mount, dan publish port hanya ke `127.0.0.1` melalui edge proxy. Jangan menjalankan binary rentan Pwn di host.

## 12. Troubleshooting

| Gejala | Penyebab / solusi |
|---|---|
| `Virtual environment tidak ditemukan` | Jalankan `py -3.12 -m venv .venv` lalu install `.\backend[dev]`. |
| `File .env belum ada` | `Copy-Item .env.example .env`, isi `SESSION_SECRET` dan `FLAG_PEPPER` dengan dua nilai acak minimal 32 karakter dan berbeda. |
| `Konfigurasi .env tidak valid` | Periksa pesan validator; pastikan secret bukan `CHANGE_ME`, panjang >= 32, berbeda, `FRONTEND_ORIGIN=http://localhost:5173`, dan `LAB_BIND_HOST=127.0.0.1`. |
| `Database belum dimigrasi atau belum di-seed` | Jalankan `scripts\migrate.py`, lalu `scripts\seed_db.py --category <kategori>` untuk kategori yang tersedia. |
| `/api/health` `challenges_active=0` | Database kosong/belum di-seed. Jalankan seeding per kategori. |
| `Port 8001/5173 sudah dipakai proses lain` | Jalankan `scripts\health-check.ps1` untuk melihat layanan; jalankan `scripts\stop-platform.ps1` untuk menghentikan proses proyek. Jika proses asing, periksa dengan `Get-NetTCPConnection -State Listen -LocalPort 8001,5173`; script tidak membunuh proses asing. |
| Halaman terbuka tetapi API gagal | Pastikan backend berjalan di `127.0.0.1:8001` dan buka frontend dari `http://localhost:5173`, bukan `127.0.0.1`/IP lain. Jalankan `health-check.ps1 -Quick`. |
| Login berhasil tetapi cookie tidak terkirim | Gunakan konsisten `http://localhost:5173` (origin harus sama dengan `FRONTEND_ORIGIN`); jangan mencampur `localhost` dan `127.0.0.1`; `Secure` cookie hanya aktif jika origin HTTPS. |
| Request mutasi ditolak `INVALID_ORIGIN` | `FRONTEND_ORIGIN` tidak sama dengan origin browser. Perbaiki `.env` dan restart backend. |
| `WARN Lab manager dan Docker` | Docker CLI ada tetapi daemon tidak berjalan, atau daemon/Compose tidak tersedia. Nyalakan Docker Desktop/Engine jika ingin memakai 10 lab Web; challenge lain tetap berjalan. |
| Health check ingin mewajibkan Docker | Jalankan `.\scripts\health-check.ps1 -RequireDocker` (akan `FAIL` bila Docker tidak siap). |
| PowerShell menolak menjalankan script | Jalankan dengan `powershell -ExecutionPolicy Bypass -File .\scripts\<script>.ps1`; jangan mengubah kebijakan mesin secara permanen. |
| Frontend gagal start | Pastikan `frontend\node_modules` ada dan jalankan `npm ci` di `frontend`; periksa `tmp\local\logs\frontend.err.log`. |
| Backend gagal start | Periksa `tmp\local\logs\backend.err.log` atau output terminal foreground; pesan umumnya menunjuk `.env`, dependency, database, atau port. |
| `npm run build` menghasilkan `frontend/dist` | Folder `dist` di-ignore Git; build produksi tidak dipakai oleh `start-platform.ps1` yang menjalankan dev server Vite. |

## 13. Security considerations

- Bind default hanya loopback (`127.0.0.1`). Jangan membuka port ke jaringan publik, jangan memakai host `0.0.0.0`, dan jangan mengekspos lewat tunnel/reverse proxy publik.
- `.env`, `data/`, `*.db`, `tmp/`, log, `.venv`, dan `node_modules` tidak boleh di-commit. Jangan pernah menaruh secret atau database lokal di Git.
- Flag asli hanya ada di `challenge.yml` sisi server dan disimpan sebagai HMAC di database; frontend, API publik, file publik, writeup, `verify.py`, dan log health check tidak memuat flag literal.
- Health check dan script startup tidak mencetak secret, password, cookie, atau flag. Tetap perlakukan output terminal dan log sebagai data lokal.
- `ALLOW_REGISTRATION=true` cocok untuk latihan lokal; jika platform diakses lebih luas, matikan registrasi dan gunakan HTTPS serta origin HTTPS yang eksplisit.
- Cookie sesi `HttpOnly` + `SameSite=Lax`; `Secure` hanya aktif bila `FRONTEND_ORIGIN` HTTPS. Jangan menonaktifkan proteksi ini.
- Container lab Web harus tetap terisolasi: jaringan internal tanpa internet, publish hanya `127.0.0.1`, non-root, read-only bila memungkinkan, `cap_drop: ALL`, `no-new-privileges`, batas resource, tanpa Docker socket/host mount.
- Jangan menjalankan binary Pwn yang sengaja rentan di host; gunakan analisis statis/verifier atau sandbox Linux terisolasi tanpa jaringan.

## 14. Pengujian lokal yang dapat diulang

```powershell
# Health check lengkap (live + deep smoke database sementara)
powershell -ExecutionPolicy Bypass -File .\scripts\health-check.ps1

# Backend tests
Set-Location .\backend
..\.venv\Scripts\python.exe -m pytest
Set-Location ..

# Frontend typecheck, unit test, build
Set-Location .\frontend
npm run typecheck
npm test
npm run build
Set-Location ..
```

E2E Playwright membutuhkan backend + frontend menyala, katalog Web ter-seed, dan Google Chrome:

```powershell
Set-Location .\frontend
npm run test:e2e
Set-Location ..
```

Catatan: E2E membuat user smoke baru di database lokal; jangan jalankan terhadap database yang tidak boleh berubah.
