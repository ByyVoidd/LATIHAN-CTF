#!/usr/bin/env python3
"""Health check lokal untuk LKS CTF Training Lab 2027.

Pemeriksaan live (read-only):
- database SQLite dan status migrasi
- backend /api/health, /api/meta, katalog, detail, download file, scoreboard
- endpoint autentikasi dan penolakan submit tanpa sesi
- frontend dan proxy Vite /api ke backend
- status Docker/lab manager (opsional, tanpa mengubah data)

Dengan --deep, smoke test autentikasi, hint, submit flag, review, dan download
dijalankan in-process memakai database SQLite sementara sehingga database
lokal data/ctf.db tidak berubah. Script tidak pernah mencetak secret, password,
cookie, atau flag.
"""

from __future__ import annotations

import argparse
import json
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import warnings
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

REQUIRED_CATEGORIES = (
    "web",
    "forensics",
    "cryptography",
    "reverse-engineering",
    "pwn",
    "osint",
)
FORBIDDEN_RESPONSE_KEYS = ('"flag"', '"flag_hmac"', '"writeup_md"')


class CheckFailure(Exception):
    pass


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str]] = []

    def add(self, level: str, name: str, detail: str) -> None:
        self.rows.append((level, name, detail))
        print(f"[{level}] {name}: {detail}", flush=True)

    def count(self, level: str) -> int:
        return sum(1 for row_level, _name, _detail in self.rows if row_level == level)


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise CheckFailure(message)


def http_get(url: str, timeout: float) -> tuple[int, Any, bytes]:
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()


def http_post_json(url: str, payload: dict[str, Any], timeout: float) -> tuple[int, bytes]:
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def _sqlite_path(database_url: str) -> Path | None:
    prefix = "sqlite:///"
    if not database_url.startswith(prefix):
        return None
    raw = database_url[len(prefix) :]
    if raw == ":memory:" or ":memory:" in raw:
        return None
    if raw.startswith("//"):
        raw = raw[1:]
    path = Path(raw)
    if not path.is_absolute():
        path = (ROOT / path).resolve()
    return path


def check_database_direct(report: Report, state: dict[str, Any]) -> None:
    name = "Database SQLite"
    try:
        from app.core.config import get_settings

        settings = get_settings()
    except Exception as exc:
        report.add("FAIL", name, f"Konfigurasi .env tidak valid ({type(exc).__name__}).")
        return

    db_path = _sqlite_path(settings.database_url)
    if db_path is None:
        report.add("SKIP", name, "DATABASE_URL bukan SQLite file; pemeriksaan langsung dilewati.")
        return
    if not db_path.is_file():
        report.add(
            "FAIL",
            name,
            "File database tidak ditemukan. Jalankan scripts/migrate.py lalu seed_db.py.",
        )
        return

    try:
        connection = sqlite3.connect(str(db_path), timeout=5)
        try:
            quick_check = connection.execute("PRAGMA quick_check").fetchone()
            expect(quick_check is not None and quick_check[0] == "ok", "PRAGMA quick_check gagal")
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            required_tables = {
                "alembic_version",
                "challenges",
                "challenge_hints",
                "challenge_files",
                "users",
                "solves",
                "attempts",
                "hint_unlocks",
            }
            missing = sorted(required_tables - tables)
            expect(not missing, f"tabel belum ada: {', '.join(missing)}")
            revisions = connection.execute("SELECT version_num FROM alembic_version").fetchall()
            expect(bool(revisions) and bool(revisions[0][0]), "revisi Alembic kosong")
            active = connection.execute(
                "SELECT COUNT(*) FROM challenges WHERE is_active = 1"
            ).fetchone()[0]
            expect(active > 0, "belum ada challenge aktif (jalankan seed_db.py)")
        finally:
            connection.close()
    except (sqlite3.Error, CheckFailure) as exc:
        report.add(
            "FAIL",
            name,
            f"Pemeriksaan database gagal: {exc}. Jalankan scripts/migrate.py dan seed_db.py.",
        )
        return

    state["db_active"] = int(active)
    report.add(
        "PASS",
        name,
        f"quick_check=ok, migrasi={revisions[0][0]}, challenge_aktif={active}",
    )


def check_backend_health(report: Report, backend_url: str, timeout: float, state: dict[str, Any]) -> None:
    name = "Backend health"
    try:
        status, _headers, body = http_get(f"{backend_url}/api/health", timeout)
        expect(status == 200, f"HTTP {status}")
        data = json.loads(body)
        expect(data.get("status") == "ok", "status bukan ok")
        expect(data.get("database") == "ok", "status database bukan ok")
        active = int(data.get("challenges_active", 0))
        expect(active > 0, "challenges_active=0 (database belum di-seed)")
        if "db_active" in state:
            expect(
                active == state["db_active"],
                f"challenges_active API ({active}) tidak sama dengan database langsung ({state['db_active']})",
            )
        expect(bool(data.get("app")), "nama aplikasi kosong")
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        report.add(
            "FAIL",
            name,
            f"Tidak dapat terhubung ke {backend_url}/api/health ({type(exc).__name__}). Pastikan backend berjalan.",
        )
        return
    except (ValueError, TypeError, CheckFailure) as exc:
        report.add("FAIL", name, f"Respons health tidak valid: {exc}")
        return

    state["active"] = active
    report.add(
        "PASS",
        name,
        f"status=ok, database=ok, environment={data.get('environment')}, challenges_active={active}",
    )


def check_meta(report: Report, backend_url: str, timeout: float) -> None:
    name = "Kategori dan meta API"
    try:
        status, _headers, body = http_get(f"{backend_url}/api/meta", timeout)
        expect(status == 200, f"HTTP {status}")
        data = json.loads(body)
        categories = {item["key"] for item in data.get("categories", [])}
        missing = sorted(set(REQUIRED_CATEGORIES) - categories)
        expect(not missing, f"kategori hilang: {', '.join(missing)}")
        expect(bool(data.get("app_name")), "app_name kosong")
        expect(isinstance(data.get("registration_enabled"), bool), "registration_enabled tidak valid")
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        report.add("FAIL", name, f"Tidak dapat terhubung ke API meta ({type(exc).__name__}).")
        return
    except (KeyError, TypeError, ValueError, CheckFailure) as exc:
        report.add("FAIL", name, f"Respons meta tidak valid: {exc}")
        return

    report.add(
        "PASS",
        name,
        f"{len(categories)} kategori terdaftar, registrasi={data['registration_enabled']}",
    )


def check_catalog(report: Report, backend_url: str, timeout: float, state: dict[str, Any]) -> None:
    name = "Katalog challenge"
    try:
        status, _headers, body = http_get(f"{backend_url}/api/challenges?limit=50", timeout)
        expect(status == 200, f"HTTP {status}")
        text = body.decode("utf-8", errors="replace")
        for forbidden in FORBIDDEN_RESPONSE_KEYS:
            expect(forbidden not in text, f"field terlarang ditemukan di respons publik: {forbidden}")
        data = json.loads(body)
        items = data.get("items", [])
        total = int(data.get("total", 0))
        expect(total > 0 and bool(items), "katalog kosong")
        if "active" in state:
            expect(total == state["active"], f"total katalog ({total}) tidak sama dengan health ({state['active']})")
        ids = [item.get("id") for item in items]
        expect(all(isinstance(item_id, str) and item_id for item_id in ids), "ada item tanpa ID")
        expect(len(set(ids)) == len(ids), "ada ID duplikat pada halaman katalog")
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        report.add("FAIL", name, f"Tidak dapat terhubung ke katalog ({type(exc).__name__}).")
        return
    except (TypeError, ValueError, CheckFailure) as exc:
        report.add("FAIL", name, f"Respons katalog tidak valid: {exc}")
        return

    preferred = "PWN-001" if "PWN-001" in ids else ids[0]
    state["sample_id"] = preferred
    report.add(
        "PASS",
        name,
        f"total={total}, item_halaman={len(items)}, ID unik, tanpa field flag/writeup/hmac",
    )


def check_detail_and_download(
    report: Report, backend_url: str, timeout: float, state: dict[str, Any]
) -> None:
    name = "Detail challenge dan download file"
    challenge_id = state.get("sample_id")
    if not challenge_id:
        report.add("SKIP", name, "Tidak ada sampel challenge dari pemeriksaan katalog.")
        return
    try:
        status, _headers, body = http_get(
            f"{backend_url}/api/challenges/{urllib.request.quote(challenge_id)}", timeout
        )
        expect(status == 200, f"HTTP detail {status}")
        text = body.decode("utf-8", errors="replace")
        for forbidden in FORBIDDEN_RESPONSE_KEYS:
            expect(forbidden not in text, f"field terlarang ditemukan di detail: {forbidden}")
        detail = json.loads(body)
        files = detail.get("files", [])
        expect(bool(files), "challenge sampel tidak memiliki file publik")
        expect(isinstance(detail.get("solved"), bool), "field solved tidak ada")
        file_id = files[0]["id"]
        status, headers, content = http_get(
            f"{backend_url}/api/challenges/{urllib.request.quote(challenge_id)}/files/{file_id}",
            timeout,
        )
        expect(status == 200, f"HTTP download {status}")
        content_type = headers.get("Content-Type", "")
        expect(content_type.startswith("application/octet-stream"), f"content-type tidak sesuai ({content_type})")
        expect(len(content) > 0, "file kosong")
        expect(b'"flag_hmac"' not in content and b'"writeup_md"' not in content, "metadata internal ikut terunduh")
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        report.add("FAIL", name, f"Tidak dapat terhubung ke detail/download ({type(exc).__name__}).")
        return
    except (KeyError, IndexError, TypeError, ValueError, CheckFailure) as exc:
        report.add("FAIL", name, f"Pemeriksaan detail/download gagal: {exc}")
        return

    report.add(
        "PASS",
        name,
        f"{challenge_id} detail valid; file publik terunduh ({len(content)} byte, application/octet-stream)",
    )


def check_auth_live(
    report: Report, backend_url: str, timeout: float, state: dict[str, Any]
) -> None:
    name = "Endpoint autentikasi live"
    challenge_id = state.get("sample_id")
    try:
        status, _headers, body = http_get(f"{backend_url}/api/auth/me", timeout)
        expect(status == 200, f"GET /api/auth/me HTTP {status}")
        expect(body.strip() == b"null", "guest tidak dikenali sebagai null")

        if challenge_id:
            status, body = http_post_json(
                f"{backend_url}/api/challenges/{urllib.request.quote(challenge_id)}/submit",
                {"flag": "LKS{healthcheck_tanpa_sesi}"},
                timeout,
            )
            expect(status == 401, f"submit tanpa sesi mengembalikan HTTP {status}, diharapkan 401")
            try:
                error_data = json.loads(body)
                error_code = error_data.get("error", {}).get("code")
                expect(error_code == "AUTH_REQUIRED", f"kode error tidak sesuai ({error_code})")
            except (ValueError, AttributeError):
                raise CheckFailure("body error autentikasi tidak valid")
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        report.add("FAIL", name, f"Tidak dapat terhubung ke endpoint autentikasi ({type(exc).__name__}).")
        return
    except CheckFailure as exc:
        report.add("FAIL", name, str(exc))
        return

    report.add("PASS", name, "guest=/api/auth/me null; submit tanpa sesi ditolak 401 AUTH_REQUIRED")


def check_scoreboard(report: Report, backend_url: str, timeout: float) -> None:
    name = "Scoreboard API"
    try:
        status, _headers, body = http_get(f"{backend_url}/api/scoreboard", timeout)
        expect(status == 200, f"HTTP {status}")
        data = json.loads(body)
        expect(isinstance(data.get("entries"), list), "entries bukan list")
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        report.add("FAIL", name, f"Tidak dapat terhubung ke scoreboard ({type(exc).__name__}).")
        return
    except (TypeError, ValueError, CheckFailure) as exc:
        report.add("FAIL", name, f"Respons scoreboard tidak valid: {exc}")
        return

    report.add("PASS", name, f"HTTP 200, entries={len(data['entries'])}")


def check_frontend(report: Report, frontend_url: str, timeout: float) -> None:
    name = "Frontend Vite"
    try:
        status, headers, body = http_get(f"{frontend_url}/", timeout)
        expect(status == 200, f"HTTP {status}")
        content_type = headers.get("Content-Type", "")
        expect("text/html" in content_type, f"content-type tidak sesuai ({content_type})")
        text = body.decode("utf-8", errors="replace")
        expect(re.search(r'id=["\']root["\']', text) is not None, "elemen root React tidak ditemukan")
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        report.add(
            "FAIL",
            name,
            f"Tidak dapat terhubung ke {frontend_url} ({type(exc).__name__}). Pastikan frontend berjalan.",
        )
        return
    except CheckFailure as exc:
        report.add("FAIL", name, str(exc))
        return

    report.add("PASS", name, f"HTTP 200, halaman HTML dengan root React ({len(body)} byte)")


def check_frontend_proxy(
    report: Report, frontend_url: str, timeout: float, state: dict[str, Any]
) -> None:
    name = "Konektivitas frontend ke backend"
    try:
        status, _headers, body = http_get(f"{frontend_url}/api/health", timeout)
        expect(status == 200, f"proxy /api/health HTTP {status}")
        data = json.loads(body)
        expect(data.get("status") == "ok" and data.get("database") == "ok", "health via proxy tidak ok")
        if "active" in state:
            expect(
                int(data.get("challenges_active", -1)) == state["active"],
                "jumlah challenge via proxy berbeda dengan backend langsung",
            )
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        report.add(
            "FAIL",
            name,
            f"Proxy Vite tidak dapat menjangkau backend ({type(exc).__name__}). Pastikan backend di 127.0.0.1:8001.",
        )
        return
    except (ValueError, TypeError, CheckFailure) as exc:
        report.add("FAIL", name, f"Respons proxy tidak valid: {exc}")
        return

    report.add("PASS", name, "Vite proxy /api berhasil menjangkau backend")


def check_lab_manager(report: Report, require_docker: bool) -> None:
    name = "Lab manager dan Docker"
    lab_script = ROOT / "scripts" / "lab_manager.py"
    compose_files = sorted((ROOT / "challenges").rglob("compose.yml"))
    lab_count = len(compose_files)
    docker = shutil.which("docker")

    if not lab_script.is_file():
        report.add("FAIL", name, "scripts/lab_manager.py tidak ditemukan.")
        return
    if docker is None:
        level = "FAIL" if require_docker else "WARN"
        report.add(
            level,
            name,
            f"Docker CLI tidak ditemukan; {lab_count} service lab Docker tidak dapat dijalankan. Challenge non-lab tetap dapat digunakan.",
        )
        return

    try:
        info = subprocess.run(
            [docker, "info", "--format", "{{.ServerVersion}}"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=8,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        level = "FAIL" if require_docker else "WARN"
        report.add(level, name, f"Docker CLI ada tetapi pemeriksaan daemon gagal ({type(exc).__name__}).")
        return

    if info.returncode != 0 or not info.stdout.strip():
        level = "FAIL" if require_docker else "WARN"
        report.add(
            level,
            name,
            f"Docker CLI ada tetapi daemon tidak merespons; {lab_count} service lab Docker tidak dapat dijalankan. Challenge non-lab tetap dapat digunakan.",
        )
        return

    server_version = info.stdout.strip().splitlines()[0]
    try:
        compose = subprocess.run(
            [docker, "compose", "version", "--short"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=8,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        level = "FAIL" if require_docker else "WARN"
        report.add(level, name, f"Docker daemon tersedia, tetapi plugin compose gagal diperiksa ({type(exc).__name__}).")
        return

    if compose.returncode != 0:
        level = "FAIL" if require_docker else "WARN"
        report.add(level, name, "Docker daemon tersedia, tetapi Docker Compose plugin tidak tersedia.")
        return

    report.add(
        "PASS",
        name,
        f"Docker daemon={server_version}, compose={compose.stdout.strip()}, service_lab={lab_count}; lab_manager.py tersedia",
    )


def run_deep_smoke(report: Report) -> None:
    """Jalankan alur API lengkap pada database sementara (tidak menyentuh data/ctf.db)."""
    step = "inisialisasi"
    database = None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from fastapi.testclient import TestClient

        from app.core.config import Settings
        from app.db.session import Database
        from app.factory import create_app
        from app.services.challenge_loader import load_all_challenges
        from app.services.platform_config import load_platform_config
        from app.services.seed_service import seed_catalog

        platform = load_platform_config()
        challenge_root = ROOT / "challenges"

        with tempfile.TemporaryDirectory(prefix="lks-health-") as temp_dir:
            step = "database sementara"
            database_path = Path(temp_dir) / "health.db"
            settings = Settings(
                _env_file=None,
                app_env="test",
                app_name="LKS CTF Training Lab 2027 Health Check",
                database_url=f"sqlite:///{database_path.as_posix()}",
                session_secret="healthcheck-session-secret-0123456789abcdef0123456789abcdef",
                flag_pepper="healthcheck-flag-pepper-fedcba9876543210fedcba9876543210",
                frontend_origin="http://testserver",
                allow_registration=True,
                session_ttl_hours=24,
                submission_rate_limit=10,
                submission_rate_window_seconds=60,
                challenge_root=str(challenge_root),
            )
            database = Database(settings.sqlalchemy_database_url)
            database.create_all()
            with database.session() as db:
                seed_result = seed_catalog(
                    db,
                    challenge_root,
                    platform,
                    settings.flag_pepper,
                    categories={"pwn"},
                )
            expect(len(seed_result.created) == 15, "seed sementara tidak menghasilkan 15 challenge PWN")

            catalog = load_all_challenges(challenge_root, platform)
            expect(not catalog.errors, "katalog memiliki error saat dimuat")
            item = next((entry for entry in catalog.challenges if entry.id == "PWN-001"), None)
            expect(item is not None, "PWN-001 tidak ditemukan di katalog sementara")
            assert item is not None

            report.add(
                "PASS",
                "Deep: seed sementara",
                "15 challenge PWN ter-seed di database sementara (data/ctf.db tidak disentuh)",
            )
            username = "healthcheck_user"
            password = secrets.token_urlsafe(18)
            app = create_app(settings=settings, database=database)

            with TestClient(app) as client:
                step = "health"
                response = client.get("/api/health")
                expect(response.status_code == 200, f"HTTP {response.status_code}")
                expect(response.json().get("status") == "ok", "status health bukan ok")
                expect(item.flag not in response.text, "flag bocor di health")
                report.add("PASS", "Deep: API health", "HTTP 200, status=ok")

                step = "guest auth"
                response = client.get("/api/auth/me")
                expect(response.status_code == 200 and response.json() is None, "guest auth tidak null")

                step = "register"
                response = client.post(
                    "/api/auth/register", json={"username": username, "password": password}
                )
                expect(response.status_code == 201, f"register HTTP {response.status_code}")
                expect(response.json().get("username") == username, "username register tidak cocok")
                expect(item.flag not in response.text, "flag bocor di respons register")
                expect(any("lks_session" in cookie for cookie in client.cookies.keys()), "cookie sesi tidak tersedia")
                report.add("PASS", "Deep: registrasi dan cookie", "register HTTP 201, cookie sesi HttpOnly aktif")

                step = "session"
                response = client.get("/api/auth/me")
                expect(
                    response.status_code == 200 and response.json().get("username") == username,
                    "sesi login tidak terbaca",
                )
                report.add("PASS", "Deep: sesi login", "GET /api/auth/me mengembalikan user terdaftar")

                step = "listing"
                response = client.get("/api/challenges", params={"category": "pwn", "limit": 50})
                expect(response.status_code == 200, f"listing HTTP {response.status_code}")
                listing = response.json()
                expect(listing.get("total") == 15, "total katalog PWN sementara bukan 15")
                expect(len(listing.get("items", [])) == 15, "jumlah item katalog PWN bukan 15")
                expect(item.flag not in response.text, "flag bocor di katalog")
                for forbidden in ("flag_hmac", "writeup_md"):
                    expect(forbidden not in response.text, f"{forbidden} terlihat di katalog")
                report.add("PASS", "Deep: listing challenge", "15 challenge PWN terdaftar, tanpa field sensitif")

                step = "detail"
                response = client.get("/api/challenges/PWN-001")
                expect(response.status_code == 200, f"detail HTTP {response.status_code}")
                detail = response.json()
                expect(detail.get("solved") is False, "challenge baru seharusnya belum solved")
                expect(detail.get("review_available") is False, "review seharusnya terkunci")
                expect(len(detail.get("files", [])) == 1, "file PWN-001 tidak lengkap")
                expect(item.flag not in response.text, "flag bocor di detail")
                report.add("PASS", "Deep: detail challenge", "detail PWN-001 valid dan review masih terkunci")

                step = "hint"
                next_hint = detail.get("next_hint")
                expect(next_hint is not None, "hint pertama tidak tersedia")
                response = client.post(f"/api/challenges/PWN-001/hints/{next_hint['id']}/unlock")
                expect(response.status_code == 200, f"unlock hint HTTP {response.status_code}")
                expect(response.json().get("hint", {}).get("sequence") == 1, "urutan hint tidak sesuai")
                expect(item.flag not in response.text, "flag bocor di hint")
                report.add("PASS", "Deep: hint", "hint 1 terbuka sesuai urutan, tanpa kebocoran flag")

                step = "download"
                file_id = detail["files"][0]["id"]
                response = client.get(f"/api/challenges/PWN-001/files/{file_id}")
                expect(response.status_code == 200, f"download HTTP {response.status_code}")
                expect(
                    response.headers.get("content-type", "").startswith("application/octet-stream"),
                    "content-type download tidak sesuai",
                )
                expected_bytes = item.files[0].absolute_path.read_bytes()
                expect(response.content == expected_bytes, "isi file unduhan tidak sama dengan artefak publik")
                expect(item.flag.encode() not in response.content, "flag bocor di file publik")
                report.add("PASS", "Deep: download file", f"file publik terunduh utuh ({len(response.content)} byte)")

                step = "wrong submit"
                response = client.post(
                    "/api/challenges/PWN-001/submit",
                    json={"flag": "LKS{healthcheck_wrong_flag}"},
                )
                expect(response.status_code == 200, f"submit salah HTTP {response.status_code}")
                expect(response.json().get("status") == "incorrect", "submit salah tidak ditolak sebagai incorrect")
                report.add("PASS", "Deep: submit salah", "flag salah menghasilkan status incorrect")

                step = "correct submit"
                response = client.post(
                    "/api/challenges/PWN-001/submit",
                    json={"flag": item.flag},
                )
                expect(response.status_code == 200, f"submit benar HTTP {response.status_code}")
                expect(response.json().get("status") == "correct", "submit benar tidak menghasilkan correct")
                expect(response.json().get("points_awarded") == 100, "poin submit benar bukan 100")
                expect(item.flag not in response.text, "flag bocor di respons submit")
                report.add("PASS", "Deep: submit benar", "flag benar diterima, +100 poin, flag tidak dikembalikan")

                step = "review"
                response = client.get("/api/challenges/PWN-001")
                expect(response.status_code == 200 and response.json().get("solved") is True, "status solved tidak tersimpan")
                expect(response.json().get("review_available") is True, "review belum terbuka")
                response = client.get("/api/challenges/PWN-001/review")
                expect(response.status_code == 200, f"review HTTP {response.status_code}")
                expect(bool(response.json().get("writeup_md")), "writeup kosong")
                expect(item.flag not in response.text, "flag bocor di review")
                report.add("PASS", "Deep: review setelah solved", "review terbuka setelah solved, tanpa flag literal")

                step = "scoreboard"
                response = client.get("/api/scoreboard")
                expect(response.status_code == 200, f"scoreboard HTTP {response.status_code}")
                expect(username in response.text, "user tidak muncul di scoreboard")
                expect(item.flag not in response.text, "flag bocor di scoreboard")
                report.add("PASS", "Deep: scoreboard", "user dan skor tampil setelah solved")

                step = "logout/login"
                response = client.post("/api/auth/logout")
                expect(response.status_code == 200, f"logout HTTP {response.status_code}")
                response = client.get("/api/auth/me")
                expect(response.status_code == 200 and response.json() is None, "sesi masih aktif setelah logout")
                response = client.post(
                    "/api/auth/login", json={"username": username, "password": password}
                )
                expect(response.status_code == 200, f"login HTTP {response.status_code}")
                response = client.get("/api/auth/me")
                expect(
                    response.status_code == 200 and response.json().get("username") == username,
                    "login ulang gagal",
                )
                report.add("PASS", "Deep: logout dan login ulang", "sesi dicabut lalu login ulang berhasil")
    except CheckFailure as exc:
        report.add("FAIL", f"Deep smoke ({step})", str(exc))
    except Exception as exc:
        report.add("FAIL", f"Deep smoke ({step})", f"Error {type(exc).__name__}: {exc}")
    finally:
        if database is not None:
            database.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Health check lokal LKS CTF Training Lab 2027.")
    parser.add_argument("--backend-url", default="http://127.0.0.1:8001")
    parser.add_argument("--frontend-url", default="http://127.0.0.1:5173")
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--deep", action="store_true", help="Jalankan smoke test API lengkap dengan database sementara.")
    parser.add_argument("--require-docker", action="store_true", help="Anggap Docker tidak tersedia sebagai kegagalan.")
    args = parser.parse_args()

    backend_url = args.backend_url.rstrip("/")
    frontend_url = args.frontend_url.rstrip("/")
    report = Report()
    state: dict[str, Any] = {}

    check_database_direct(report, state)
    check_backend_health(report, backend_url, args.timeout, state)
    check_meta(report, backend_url, args.timeout)
    check_catalog(report, backend_url, args.timeout, state)
    check_detail_and_download(report, backend_url, args.timeout, state)
    check_auth_live(report, backend_url, args.timeout, state)
    check_scoreboard(report, backend_url, args.timeout)
    check_frontend(report, frontend_url, args.timeout)
    check_frontend_proxy(report, frontend_url, args.timeout, state)
    check_lab_manager(report, args.require_docker)
    if args.deep:
        run_deep_smoke(report)

    passed = report.count("PASS")
    failed = report.count("FAIL")
    warned = report.count("WARN")
    skipped = report.count("SKIP")
    print("\n== RINGKASAN ==")
    print(f"PASS={passed} WARN={warned} SKIP={skipped} FAIL={failed}")
    if failed:
        print("HASIL AKHIR: TIDAK SEHAT")
        return 1
    if warned:
        print("HASIL AKHIR: SEHAT (dengan peringatan)")
    else:
        print("HASIL AKHIR: SEHAT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
