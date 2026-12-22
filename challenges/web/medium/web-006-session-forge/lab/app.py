"""WEB-006 Session Forge lab service (intentionally vulnerable, isolated)."""

from __future__ import annotations

import base64
import json
import os
import sys
import urllib.parse
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FLAG = os.environ.get("LAB_FLAG", "")
if not FLAG.startswith("LKS{"):
    print("LAB_FLAG belum diisi. Jalankan lab lewat scripts/lab_manager.py.", file=sys.stderr)
    raise SystemExit(1)

STYLE = """
body{margin:0;background:#0b1220;color:#e6eefb;font:16px/1.6 system-ui,sans-serif}
main{max-width:720px;margin:48px auto;padding:28px;background:#111b2e;border:1px solid #24344f;border-radius:16px}
h1{margin-top:0;font-size:1.8rem}a{color:#4ff0c0}code,pre{font-family:ui-monospace,Consolas,monospace;background:#08101d;padding:2px 6px;border-radius:6px}
pre{padding:12px;overflow:auto}.muted{color:#8fa3bd}.error{color:#ff9aa7}.ok{color:#4ff0c0}
input{width:100%;box-sizing:border-box;padding:9px 11px;margin:4px 0 14px;border:1px solid #2d4262;border-radius:9px;background:#08101d;color:#e6eefb}
button{padding:10px 16px;border:0;border-radius:9px;background:#4ff0c0;color:#042119;font-weight:700;cursor:pointer}
.card{padding:14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:14px 0}
"""


def page(title: str, content: str) -> bytes:
    return (
        f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>{title}</title>"
        f"<style>{STYLE}</style></head><body><main>{content}</main></body></html>"
    ).encode("utf-8")


def encode_session(data: dict) -> str:
    raw = json.dumps(data, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_session(token: str) -> dict | None:
    try:
        padded = token + "=" * (-len(token) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
        return data if isinstance(data, dict) else None
    except Exception:  # noqa: BLE001
        return None


def login_form(error: str = "") -> bytes:
    message = f"<p class='error'>{error}</p>" if error else ""
    return page(
        "Session Forge — Login",
        "<h1>Session Forge</h1><p class='muted'>Portal laporan internal (simulasi).</p>"
        f"{message}<form method='post' action='/login'>"
        "<label>Username<input name='username' value='guest' autocomplete='off'></label>"
        "<label>Password<input name='password' type='password' value='guest123' autocomplete='off'></label>"
        "<button type='submit'>Masuk</button></form>"
        "<p class='muted'>Akun demo: <code>guest</code> / <code>guest123</code></p>",
    )


class Handler(BaseHTTPRequestHandler):
    server_version = "SessionForge/1.0"

    def log_message(self, fmt: str, *args) -> None:  # noqa: A003
        return

    def _send(self, status: int, body: bytes, content_type: str = "text/html; charset=utf-8", **headers) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _redirect(self, location: str, cookies_out: list[str] | None = None) -> None:
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        for item in cookies_out or []:
            self.send_header("Set-Cookie", item)
        self.end_headers()

    def _session(self) -> dict | None:
        raw = self.headers.get("Cookie", "")
        jar = cookies.SimpleCookie()
        try:
            jar.load(raw)
        except cookies.CookieError:
            return None
        morsel = jar.get("session")
        return decode_session(morsel.value) if morsel is not None else None

    def do_GET(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        session = self._session()
        if path == "/":
            links = (
                "<p><a href='/dashboard'>Dashboard</a> · <a href='/login'>Login</a></p>"
                if session
                else "<p><a href='/login'>Masuk sebagai guest</a></p>"
            )
            self._send(
                200,
                page(
                    "Session Forge",
                    "<h1>Session Forge</h1><p>Portal laporan internal untuk staf regional.</p>"
                    "<div class='card'>Semua data sesi dikelola oleh aplikasi klien.</div>" + links,
                ),
            )
            return
        if path == "/login":
            self._send(200, login_form())
            return
        if path == "/dashboard":
            if not session:
                self._redirect("/login")
                return
            role = str(session.get("role", "unknown"))
            content = (
                "<h1>Dashboard</h1>"
                f"<p>Halo, <code>{session.get('user', '?')}</code>. Role kamu: <code>{role}</code>.</p>"
                "<div class='card'>Laporan admin tersedia di <a href='/admin/export'>/admin/export</a>.</div>"
                "<p><a href='/'>Kembali</a></p>"
            )
            self._send(200, page("Session Forge — Dashboard", content))
            return
        if path == "/admin/export":
            if not session or session.get("role") != "admin":
                self._send(
                    403,
                    page(
                        "403",
                        "<h1>403 — Akses ditolak</h1><p>Endpoint ini membutuhkan role <code>admin</code>.</p>"
                        "<p><a href='/dashboard'>Kembali ke dashboard</a></p>",
                    ),
                )
                return
            self._send(200, FLAG.encode("utf-8"), "text/plain; charset=utf-8")
            return
        self._send(404, page("404", "<h1>404</h1><p>Halaman tidak ditemukan.</p><p><a href='/'>Beranda</a></p>"))

    def do_POST(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path != "/login":
            self._send(404, page("404", "<h1>404</h1><p>Halaman tidak ditemukan.</p>"))
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        form = urllib.parse.parse_qs(self.rfile.read(min(length, 8192)).decode("utf-8", "replace"))
        username = form.get("username", [""])[0]
        password = form.get("password", [""])[0]
        if username == "guest" and password == "guest123":
            token = encode_session({"user": "guest", "role": "guest"})
            self._redirect("/dashboard", [f"session={token}; Path=/; HttpOnly; SameSite=Lax"])
            return
        self._send(401, login_form("Username atau password salah."))


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8080), Handler)
    server.serve_forever()
