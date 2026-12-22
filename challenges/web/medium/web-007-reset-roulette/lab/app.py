"""WEB-007 Reset Roulette lab service (intentionally vulnerable, isolated)."""

from __future__ import annotations

import datetime as dt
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
USERS: dict[str, str] = {"operator": "locked-" + secrets.token_hex(12)}
SESSIONS: dict[str, str] = {}

STYLE = """
body{margin:0;background:#0b1220;color:#e6eefb;font:16px/1.6 system-ui,sans-serif}
main{max-width:760px;margin:48px auto;padding:28px;background:#111b2e;border:1px solid #24344f;border-radius:16px}
h1{margin-top:0;font-size:1.8rem}a{color:#4ff0c0}code,pre{font-family:ui-monospace,Consolas,monospace;background:#08101d;padding:2px 6px;border-radius:6px}
pre{padding:12px;overflow:auto}.muted{color:#8fa3bd}.card{padding:14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:14px 0}
input{width:100%;box-sizing:border-box;padding:9px 11px;margin:4px 0 14px;border:1px solid #2d4262;border-radius:9px;background:#08101d;color:#e6eefb}
button{padding:10px 16px;border:0;border-radius:9px;background:#4ff0c0;color:#042119;font-weight:700;cursor:pointer}
"""

RESET_JS = """// Legacy password reset helper (client-side, v1).
// The same rolling hash is still used by the server for reset tokens.
function legacyResetToken(username, dateStr) {
  var input = username + ":" + dateStr;
  var h = 2166136261;
  for (var i = 0; i < input.length; i++) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0).toString(16).padStart(8, "0").slice(0, 6);
}
"""


def page(title: str, content: str, extra_head: str = "") -> bytes:
    return (
        f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>{title}</title>"
        f"{extra_head}<style>{STYLE}</style></head><body><main>{content}</main></body></html>"
    ).encode("utf-8")


def utc_date_string() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d")


def reset_token(username: str, date_str: str) -> str:
    data = f"{username}:{date_str}".encode("utf-8")
    h = 2166136261
    for byte in data:
        h ^= byte
        h = (h * 16777619) & 0xFFFFFFFF
    return f"{h:08x}"[:6]


def login_page(error: str = "") -> bytes:
    message = f"<p style='color:#ff9aa7'>{html.escape(error)}</p>" if error else ""
    return page(
        "Reset Roulette — Login",
        "<h1>Reset Roulette</h1><p class='muted'>Portal operator regional (simulasi).</p>"
        f"{message}<form method='post' action='/login'>"
        "<label>Username<input name='username' value='operator' autocomplete='off'></label>"
        "<label>Password<input name='password' type='password' autocomplete='off'></label>"
        "<button type='submit'>Masuk</button></form>"
        "<div class='card'><strong>Lupa password?</strong> Kirim <code>POST /forgot</code> dengan "
        "<code>username=operator</code>. Aplikasi memakai helper reset lama di "
        "<a href='/static/reset.js'>/static/reset.js</a>.</div>",
        "<script src='/static/reset.js'></script>",
    )


class Handler(BaseHTTPRequestHandler):
    server_version = "ResetRoulette/1.0"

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

    def _json(self, status: int, payload: dict) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json")

    def _redirect(self, location: str, cookies_out: list[str] | None = None) -> None:
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        for item in cookies_out or []:
            self.send_header("Set-Cookie", item)
        self.end_headers()

    def _read_form(self) -> dict[str, str]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(min(length, 8192)).decode("utf-8", "replace")
        parsed = urllib.parse.parse_qs(raw)
        return {key: values[0] for key, values in parsed.items() if values}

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
                    "Reset Roulette",
                    "<h1>Reset Roulette</h1><p>Portal operator regional (simulasi).</p>"
                    "<div class='card'><p>Login: <a href='/login'>/login</a></p>"
                    "<p>Lupa password: <code>POST /forgot</code> (form: <code>username</code>)</p>"
                    "<p>Reset: <code>POST /reset</code> (form: <code>username</code>, <code>token</code>, "
                    "<code>new_password</code>)</p></div>",
                ),
            )
            return
        if path == "/login":
            self._send(200, login_page())
            return
        if path == "/static/reset.js":
            self._send(200, RESET_JS.encode("utf-8"), "application/javascript; charset=utf-8")
            return
        if path == "/admin":
            user = self._session_user()
            if user is None:
                self._redirect("/login")
                return
            if user != "operator":
                self._send(403, page("403", "<h1>403</h1><p>Hanya operator yang boleh membuka halaman ini.</p>"))
                return
            self._send(
                200,
                page(
                    "Operator Console",
                    f"<h1>Operator Console</h1><p>Selamat datang, operator.</p><pre>{html.escape(FLAG)}</pre>",
                ),
            )
            return
        self._send(404, page("404", "<h1>404</h1><p>Halaman tidak ditemukan.</p>"))

    def do_POST(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        form = self._read_form()
        if path == "/forgot":
            username = form.get("username", "")
            with LOCK:
                exists = username in USERS
            if not exists:
                self._json(404, {"error": "user_not_found"})
                return
            self._json(
                200,
                {
                    "status": "sent",
                    "username": username,
                    "utc_date": utc_date_string(),
                    "delivery": "manual",
                    "note": "Token reset dibuat dari username dan tanggal UTC memakai legacyResetToken().",
                },
            )
            return
        if path == "/reset":
            username = form.get("username", "")
            token = form.get("token", "")
            new_password = form.get("new_password", "")
            if username not in USERS:
                self._json(404, {"error": "user_not_found"})
                return
            if len(new_password) < 8:
                self._json(400, {"error": "password_too_short"})
                return
            expected = reset_token(username, utc_date_string())
            if not secrets.compare_digest(token, expected):
                self._json(400, {"error": "invalid_token"})
                return
            with LOCK:
                USERS[username] = new_password
            self._json(200, {"status": "password_updated", "username": username})
            return
        if path == "/login":
            username = form.get("username", "")
            password = form.get("password", "")
            with LOCK:
                valid = USERS.get(username) == password
                token = secrets.token_urlsafe(24)
                if valid:
                    SESSIONS[token] = username
            if not valid:
                self._send(401, login_page("Username atau password salah."))
                return
            self._redirect("/admin", [f"sid={token}; Path=/; HttpOnly; SameSite=Lax"])
            return
        self._json(404, {"error": "not_found"})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
