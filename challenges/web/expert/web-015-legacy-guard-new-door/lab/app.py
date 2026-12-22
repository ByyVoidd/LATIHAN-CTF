"""WEB-015 Legacy Guard, New Door lab service (intentionally vulnerable, isolated)."""

from __future__ import annotations

import html
import json
import os
import secrets
import sys
import threading
import urllib.parse
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FLAG = os.environ.get("LAB_FLAG", "")
if not FLAG.startswith("LKS{"):
    print("LAB_FLAG belum diisi. Jalankan lab lewat scripts/lab_manager.py.", file=sys.stderr)
    raise SystemExit(1)

LOCK = threading.Lock()
SESSIONS: dict[str, str] = {}
USERS: dict[str, dict[str, str]] = {
    "auditor": {
        "password": "audit-pass-2027",
        "role": "auditor",
        "region": "north",
        "display_name": "Regional Auditor",
    },
    "operator": {
        "password": "operator-" + secrets.token_hex(12),
        "role": "admin",
        "region": "north",
        "display_name": "Ledger Operator",
    },
}
CURRENT_PERIOD = "p-2027-q4"
PERIOD_KEYS = {
    "p-2027-q3": "lk-" + secrets.token_hex(8),
    CURRENT_PERIOD: "lk-" + secrets.token_hex(8),
}
PERIODS = [
    {
        "id": "p-2027-q3",
        "label": "Q3 2027",
        "region": "north",
        "status": "closed",
    },
    {
        "id": CURRENT_PERIOD,
        "label": "Q4 2027",
        "region": "north",
        "status": "open",
    },
]

OPENAPI = {
    "openapi": "3.0.3",
    "info": {
        "title": "Legacy Ledger Guard API",
        "version": "2.0.0",
        "description": "API v2 untuk ekspor ledger regional. Endpoint v1 dipertahankan sementara.",
    },
    "paths": {
        "/api/v2/status": {"get": {"summary": "Status API v2 dan tautan dokumentasi"}},
        "/api/v2/me": {"get": {"summary": "Profil sesi saat ini"}},
        "/api/ledger/periods": {"get": {"summary": "Daftar periode ledger"}},
        "/api/ledger/periods/{period_id}": {"get": {"summary": "Detail periode dan kunci akses"}},
        "/api/v2/admin/ledger/export": {
            "get": {
                "summary": "Ekspor ledger admin (v2)",
                "description": "Membutuhkan sesi, X-Ledger-Region, dan X-Period-Key.",
                "parameters": [
                    {"name": "X-Ledger-Region", "in": "header", "required": True, "schema": {"type": "string"}},
                    {"name": "X-Period-Key", "in": "header", "required": True, "schema": {"type": "string"}},
                ],
            }
        },
    },
}

STYLE = """
body{margin:0;background:#0b1220;color:#e6eefb;font:16px/1.6 system-ui,sans-serif}
main{max-width:800px;margin:48px auto;padding:28px;background:#111b2e;border:1px solid #24344f;border-radius:16px}
h1{margin-top:0;font-size:1.8rem}a{color:#4ff0c0}code,pre{font-family:ui-monospace,Consolas,monospace;background:#08101d;padding:2px 6px;border-radius:6px}
pre{padding:12px;overflow:auto}.muted{color:#8fa3bd}.card{padding:14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:14px 0}
"""


def page(title: str, content: str) -> bytes:
    return (
        f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>{title}</title>"
        f"<style>{STYLE}</style></head><body><main>{content}</main></body></html>"
    ).encode("utf-8")


def public_user(username: str) -> dict[str, str]:
    user = USERS[username]
    return {
        "username": username,
        "display_name": user["display_name"],
        "role": user["role"],
        "region": user["region"],
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "LegacyGuard/2.0"

    def log_message(self, fmt: str, *args) -> None:  # noqa: A003
        return

    def _send(self, status: int, body: bytes, content_type: str = "application/json; charset=utf-8", **headers) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, payload: dict, **headers) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"), **headers)

    def _body_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(min(max(length, 0), 16384))
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {}

    def _session_user(self) -> str | None:
        jar = cookies.SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
        except cookies.CookieError:
            return None
        morsel = jar.get("sid")
        if morsel is None:
            return None
        with LOCK:
            return SESSIONS.get(morsel.value)

    def do_GET(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path == "/":
            self._send(
                200,
                page(
                    "Legacy Guard",
                    "<h1>Legacy Guard Ledger</h1><p class='muted'>Portal audit ledger regional (simulasi).</p>"
                    "<div class='card'><p>Login API: <code>POST /api/login</code> JSON "
                    "<code>{\"username\":\"auditor\",\"password\":\"audit-pass-2027\"}</code></p>"
                    "<p>Status API v2: <a href='/api/v2/status'>/api/v2/status</a></p>"
                    "<p>OpenAPI v2: <a href='/api/v2/openapi.json'>/api/v2/openapi.json</a></p>"
                    "<p>Daftar periode: <code>GET /api/ledger/periods</code> (butuh sesi)</p>"
                    "<p>Ekspor v1: <code>GET /api/v1/admin/ledger/export</code> (butuh admin)</p></div>",
                ),
            )
            return
        if path == "/api/v2/status":
            self._json(
                200,
                {
                    "status": "ok",
                    "api_version": "v2",
                    "service": "legacy-ledger-guard",
                    "documentation": "/api/v2/openapi.json",
                    "legacy_endpoint": "/api/v1/admin/ledger/export",
                },
            )
            return
        if path == "/api/v2/openapi.json":
            self._json(200, OPENAPI)
            return
        if path == "/api/v1/admin/ledger/export":
            username = self._session_user()
            if username is None:
                self._json(401, {"error": "authentication_required"})
                return
            if USERS[username]["role"] != "admin":
                self._json(403, {"error": "admin_role_required", "role": USERS[username]["role"]})
                return
            self._json(200, {"export": "ledger-v1", "flag": FLAG})
            return
        if path == "/api/ledger/periods":
            username = self._session_user()
            if username is None:
                self._json(401, {"error": "authentication_required"})
                return
            self._json(200, {"periods": PERIODS, "current": CURRENT_PERIOD})
            return
        if path.startswith("/api/ledger/periods/"):
            username = self._session_user()
            if username is None:
                self._json(401, {"error": "authentication_required"})
                return
            period_id = urllib.parse.unquote(path[len("/api/ledger/periods/"):])
            period = next((item for item in PERIODS if item["id"] == period_id), None)
            if period is None:
                self._json(404, {"error": "period_not_found"})
                return
            # Intentionally vulnerable: any authenticated user can read the period access key.
            self._json(
                200,
                {
                    **period,
                    "access_key": PERIOD_KEYS[period_id],
                    "note": "Kunci akses periode dipakai oleh endpoint ekspor v2.",
                },
            )
            return
        if path == "/api/v2/me":
            username = self._session_user()
            if username is None:
                self._json(401, {"error": "authentication_required"})
                return
            self._json(200, public_user(username))
            return
        if path == "/api/v2/admin/ledger/export":
            username = self._session_user()
            if username is None:
                self._json(401, {"error": "authentication_required"})
                return
            region = self.headers.get("X-Ledger-Region", "")
            period_key = self.headers.get("X-Period-Key", "")
            # Intentionally vulnerable: v2 checks identity headers but never checks the admin role.
            if region != USERS[username]["region"]:
                self._json(403, {"error": "region_header_mismatch", "expected_region": USERS[username]["region"]})
                return
            if not period_key or not secrets.compare_digest(period_key, PERIOD_KEYS[CURRENT_PERIOD]):
                self._json(403, {"error": "valid_period_key_required"})
                return
            self._json(
                200,
                {
                    "export": "ledger-v2",
                    "period": CURRENT_PERIOD,
                    "region": region,
                    "flag": FLAG,
                },
            )
            return
        self._json(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path != "/api/login":
            self._json(404, {"error": "not_found"})
            return
        payload = self._body_json()
        username = str(payload.get("username", ""))
        password = str(payload.get("password", ""))
        with LOCK:
            user = USERS.get(username)
            valid = user is not None and secrets.compare_digest(user["password"], password)
            token = secrets.token_urlsafe(24)
            if valid:
                SESSIONS[token] = username
        if not valid:
            self._json(401, {"error": "invalid_credentials"})
            return
        self._json(
            200,
            {"status": "ok", "user": public_user(username)},
            Set_Cookie=f"sid={token}; Path=/; HttpOnly; SameSite=Lax",
        )


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
