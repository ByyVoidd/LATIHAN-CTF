"""WEB-008 Invoice Neighbour lab service (intentionally vulnerable, isolated)."""

from __future__ import annotations

import html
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
USERS = {"guest": "guestpass"}

INVOICES: dict[int, dict[str, str]] = {
    1001: {
        "owner": "guest",
        "customer": "Guest Workspace",
        "amount": "Rp125.000",
        "status": "PAID",
        "note": "Invoice latihan milik akun guest. Tidak ada catatan internal di sini.",
    },
    1002: {
        "owner": "finance",
        "customer": "Northwind Latihan Pty",
        "amount": "Rp4.750.000",
        "status": "OVERDUE",
        "note": "Catatan internal: kredit pajak belum ditutup. Token audit: " + FLAG,
    },
    1003: {
        "owner": "finance",
        "customer": "Contoso Simulasi Ltd",
        "amount": "Rp980.000",
        "status": "PAID",
        "note": "Pembayaran diterima. Tidak ada tindak lanjut.",
    },
}

STYLE = """
body{margin:0;background:#0b1220;color:#e6eefb;font:16px/1.6 system-ui,sans-serif}
main{max-width:780px;margin:48px auto;padding:28px;background:#111b2e;border:1px solid #24344f;border-radius:16px}
h1{margin-top:0;font-size:1.8rem}a{color:#4ff0c0}code,pre{font-family:ui-monospace,Consolas,monospace;background:#08101d;padding:2px 6px;border-radius:6px}
.muted{color:#8fa3bd}.card{padding:14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:14px 0}
input{width:100%;box-sizing:border-box;padding:9px 11px;margin:4px 0 14px;border:1px solid #2d4262;border-radius:9px;background:#08101d;color:#e6eefb}
button{padding:10px 16px;border:0;border-radius:9px;background:#4ff0c0;color:#042119;font-weight:700;cursor:pointer}
table{width:100%;border-collapse:collapse}td,th{padding:7px 4px;border-bottom:1px solid #24344f;text-align:left}
"""


def page(title: str, content: str) -> bytes:
    return (
        f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>{title}</title>"
        f"<style>{STYLE}</style></head><body><main>{content}</main></body></html>"
    ).encode("utf-8")


def login_page(error: str = "") -> bytes:
    message = f"<p style='color:#ff9aa7'>{html.escape(error)}</p>" if error else ""
    return page(
        "Invoice Neighbour — Login",
        "<h1>Invoice Neighbour</h1><p class='muted'>Portal faktur latihan (simulasi).</p>"
        f"{message}<form method='post' action='/login'>"
        "<label>Username<input name='username' value='guest' autocomplete='off'></label>"
        "<label>Password<input name='password' type='password' value='guestpass' autocomplete='off'></label>"
        "<button type='submit'>Masuk</button></form>"
        "<p class='muted'>Akun demo: <code>guest</code> / <code>guestpass</code></p>",
    )


class Handler(BaseHTTPRequestHandler):
    server_version = "InvoiceLab/1.0"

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
        parts = urllib.parse.urlsplit(self.path)
        path = parts.path
        if path == "/":
            self._send(
                200,
                page(
                    "Invoice Neighbour",
                    "<h1>Invoice Neighbour</h1><p class='muted'>Portal faktur latihan (simulasi).</p>"
                    "<div class='card'><p><a href='/login'>Login</a> · <a href='/invoices'>Daftar faktur</a></p></div>",
                ),
            )
            return
        if path == "/login":
            self._send(200, login_page())
            return
        user = self._session_user()
        if path == "/invoices":
            if user is None:
                self._redirect("/login")
                return
            rows = "".join(
                f"<tr><td>#{number}</td><td>{html.escape(item['customer'])}</td>"
                f"<td><a href='/invoice?id={number}'>Lihat</a></td></tr>"
                for number, item in sorted(INVOICES.items())
                if item["owner"] == user
            )
            self._send(
                200,
                page(
                    "Invoice Neighbour — Invoices",
                    f"<h1>Faktur milik {html.escape(user)}</h1>"
                    "<table><tr><th>ID</th><th>Pelanggan</th><th>Aksi</th></tr>"
                    f"{rows}</table><p><a href='/'>Beranda</a></p>",
                ),
            )
            return
        if path == "/invoice":
            if user is None:
                self._redirect("/login")
                return
            query = urllib.parse.parse_qs(parts.query)
            try:
                number = int(query.get("id", ["0"])[0])
            except ValueError:
                number = 0
            invoice = INVOICES.get(number)
            if invoice is None:
                self._send(404, page("404", "<h1>Faktur tidak ditemukan</h1><p><a href='/invoices'>Kembali</a></p>"))
                return
            content = (
                f"<h1>Faktur #{number}</h1>"
                f"<div class='card'><p><strong>Pelanggan:</strong> {html.escape(invoice['customer'])}</p>"
                f"<p><strong>Jumlah:</strong> {html.escape(invoice['amount'])}</p>"
                f"<p><strong>Status:</strong> {html.escape(invoice['status'])}</p>"
                f"<p><strong>Catatan:</strong> {html.escape(invoice['note'])}</p></div>"
                "<p><a href='/invoices'>Kembali ke daftar faktur</a></p>"
            )
            self._send(200, page(f"Invoice Neighbour — #{number}", content))
            return
        self._send(404, page("404", "<h1>404</h1><p>Halaman tidak ditemukan.</p>"))

    def do_POST(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path != "/login":
            self._send(404, page("404", "<h1>404</h1><p>Halaman tidak ditemukan.</p>"))
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        form = urllib.parse.parse_qs(self.rfile.read(min(length, 8192)).decode("utf-8", "replace"))
        username = form.get("username", [""])[0]
        password = form.get("password", [""])[0]
        if USERS.get(username) == password:
            token = secrets.token_urlsafe(24)
            with LOCK:
                SESSIONS[token] = username
            self._redirect("/invoices", [f"sid={token}; Path=/; HttpOnly; SameSite=Lax"])
            return
        self._send(401, login_page("Username atau password salah."))


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
