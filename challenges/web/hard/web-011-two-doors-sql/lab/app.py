"""WEB-011 Two Doors SQL lab service (intentionally vulnerable, isolated)."""

from __future__ import annotations

import html
import os
import secrets
import sqlite3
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
SESSIONS: dict[str, dict] = {}
DB = sqlite3.connect(":memory:", check_same_thread=False)
DB.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT)")
DB.execute("CREATE TABLE tickets (id INTEGER PRIMARY KEY, title TEXT, body TEXT)")
DB.execute("CREATE TABLE secrets (id INTEGER PRIMARY KEY, name TEXT, value TEXT)")
DB.executemany(
    "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
    [
        ("admin", "admin-" + secrets.token_hex(16), "admin"),
        ("agent", "agent-pass-2027", "agent"),
    ],
)
DB.executemany(
    "INSERT INTO tickets (title, body) VALUES (?, ?)",
    [
        ("T-100 Reset password agent", "Permintaan reset selesai ditangani."),
        ("T-101 Akses VPN regional", "Log akses terakhir terlihat normal."),
        ("T-102 Laporan biaya perjalanan", "Menunggu persetujuan tim keuangan."),
    ],
)
DB.execute("INSERT INTO secrets (name, value) VALUES (?, ?)", ("audit_flag", FLAG))
DB.commit()

STYLE = """
body{margin:0;background:#0b1220;color:#e6eefb;font:16px/1.6 system-ui,sans-serif}
main{max-width:800px;margin:48px auto;padding:28px;background:#111b2e;border:1px solid #24344f;border-radius:16px}
h1{margin-top:0;font-size:1.8rem}a{color:#4ff0c0}code,pre{font-family:ui-monospace,Consolas,monospace;background:#08101d;padding:2px 6px;border-radius:6px}
pre{padding:12px;overflow:auto}.muted{color:#8fa3bd}.card{padding:14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:14px 0}
input{width:100%;box-sizing:border-box;padding:9px 11px;margin:4px 0 14px;border:1px solid #2d4262;border-radius:9px;background:#08101d;color:#e6eefb}
button{padding:10px 16px;border:0;border-radius:9px;background:#4ff0c0;color:#042119;font-weight:700;cursor:pointer}
table{width:100%;border-collapse:collapse;margin-top:12px}td,th{padding:8px 6px;border-bottom:1px solid #24344f;text-align:left;vertical-align:top}
"""


def page(title: str, content: str) -> bytes:
    return (
        f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>{title}</title>"
        f"<style>{STYLE}</style></head><body><main>{content}</main></body></html>"
    ).encode("utf-8")


def login_page(error: str = "") -> bytes:
    message = f"<p style='color:#ff9aa7'>{html.escape(error)}</p>" if error else ""
    return page(
        "Two Doors SQL — Login",
        "<h1>Helpdesk SQL</h1><p class='muted'>Portal tiket internal (simulasi).</p>"
        f"{message}<form method='post' action='/login'>"
        "<label>Username<input name='username' autocomplete='off'></label>"
        "<label>Password<input name='password' type='password' autocomplete='off'></label>"
        "<button type='submit'>Masuk</button></form>"
        "<p class='muted'>Akun staf demo: <code>agent</code> / <code>agent-pass-2027</code></p>",
    )


class Handler(BaseHTTPRequestHandler):
    server_version = "HelpdeskSQL/1.0"

    def log_message(self, fmt: str, *args) -> None:  # noqa: A003
        return

    def _send(self, status: int, body: bytes, content_type: str = "text/html; charset=utf-8") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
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
        if parts.path == "/":
            self._send(
                200,
                page(
                    "Two Doors SQL",
                    "<h1>Helpdesk SQL</h1><p class='muted'>Portal tiket internal (simulasi).</p>"
                    "<div class='card'><p><a href='/login'>Login staf</a> · <a href='/tickets'>Cari tiket</a></p>"
                    "<p>Pencarian tiket: <code>/tickets?q=kata-kunci</code></p></div>",
                ),
            )
            return
        if parts.path == "/login":
            self._send(200, login_page())
            return
        if parts.path == "/tickets":
            session = self._session()
            if session is None:
                self._redirect("/login")
                return
            query = urllib.parse.parse_qs(parts.query)
            q = query.get("q", [""])[0]
            rows: list[tuple] = []
            error = ""
            if q:
                # Intentionally vulnerable: user input is formatted into the SQL query.
                sql = f"SELECT title, body FROM tickets WHERE title LIKE '%{q}%' OR body LIKE '%{q}%'"
                try:
                    with LOCK:
                        rows = DB.execute(sql).fetchall()
                except sqlite3.Error as exc:
                    error = f"Query error: {exc}"
            table = ""
            if rows:
                body_rows = "".join(
                    f"<tr><td>{html.escape(str(title))}</td><td>{html.escape(str(body))}</td></tr>"
                    for title, body in rows
                )
                table = (
                    "<table><tr><th>Judul</th><th>Isi</th></tr>"
                    f"{body_rows}</table>"
                )
            error_html = f"<p style='color:#ff9aa7'>{html.escape(error)}</p>" if error else ""
            self._send(
                200,
                page(
                    "Helpdesk SQL — Tickets",
                    f"<h1>Tiket</h1><p class='muted'>Masuk sebagai <code>{html.escape(session['username'])}</code> "
                    f"({html.escape(session['role'])}).</p>"
                    "<form method='get' action='/tickets'><label>Cari tiket"
                    f"<input name='q' value='{html.escape(q)}' placeholder='kata kunci'></label>"
                    "<button type='submit'>Cari</button></form>"
                    f"{error_html}{table}<p><a href='/'>Beranda</a></p>",
                ),
            )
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
        # Intentionally vulnerable: classic string-formatted authentication query.
        sql = f"SELECT id, username, role FROM users WHERE username = '{username}' AND password = '{password}'"
        row = None
        try:
            with LOCK:
                row = DB.execute(sql).fetchone()
        except sqlite3.Error:
            row = None
        if row is None:
            self._send(401, login_page("Username atau password salah."))
            return
        token = secrets.token_urlsafe(24)
        with LOCK:
            SESSIONS[token] = {"id": row[0], "username": row[1], "role": row[2]}
        self._redirect("/tickets", [f"sid={token}; Path=/; HttpOnly; SameSite=Lax"])


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
