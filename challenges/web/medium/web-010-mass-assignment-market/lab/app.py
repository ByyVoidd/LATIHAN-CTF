"""WEB-010 Mass Assignment Market lab service (intentionally vulnerable, isolated)."""

from __future__ import annotations

import html
import json
import os
import secrets
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FLAG = os.environ.get("LAB_FLAG", "")
if not FLAG.startswith("LKS{"):
    print("LAB_FLAG belum diisi. Jalankan lab lewat scripts/lab_manager.py.", file=sys.stderr)
    raise SystemExit(1)

LOCK = threading.Lock()
SESSIONS: dict[str, str] = {}
PROFILES: dict[str, dict[str, str]] = {
    "guest": {
        "username": "guest",
        "password": "guestpass",
        "role": "member",
        "display_name": "Guest Member",
        "note": "Akun demo untuk latihan API.",
    }
}

STYLE = """
body{margin:0;background:#0b1220;color:#e6eefb;font:16px/1.6 system-ui,sans-serif}
main{max-width:820px;margin:48px auto;padding:28px;background:#111b2e;border:1px solid #24344f;border-radius:16px}
h1{margin-top:0;font-size:1.8rem}a{color:#4ff0c0}code,pre{font-family:ui-monospace,Consolas,monospace;background:#08101d;padding:2px 6px;border-radius:6px}
pre{padding:12px;overflow:auto}.muted{color:#8fa3bd}.card{padding:14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:14px 0}
"""


def page(title: str, content: str) -> bytes:
    return (
        f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>{title}</title>"
        f"<style>{STYLE}</style></head><body><main>{content}</main></body></html>"
    ).encode("utf-8")


def public_profile(profile: dict[str, str]) -> dict[str, str]:
    return {
        "username": profile["username"],
        "display_name": profile["display_name"],
        "role": profile["role"],
        "note": profile["note"],
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "MarketAPI/1.0"

    def log_message(self, fmt: str, *args) -> None:  # noqa: A003
        return

    def _send(self, status: int, body: bytes, content_type: str = "application/json; charset=utf-8") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, payload: dict) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"))

    def _body_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(min(length, 32768))
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {}

    def _auth_user(self) -> str | None:
        header = self.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return None
        token = header[7:].strip()
        with LOCK:
            return SESSIONS.get(token)

    def do_GET(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path == "/":
            self._send(
                200,
                page(
                    "Mass Assignment Market",
                    "<h1>Mass Assignment Market</h1><p class='muted'>API pasar komunitas (simulasi).</p>"
                    "<div class='card'><p>Dokumentasi ringkas:</p><ul>"
                    "<li><code>POST /api/login</code> dengan JSON <code>{\"username\":\"guest\",\"password\":\"guestpass\"}</code></li>"
                    "<li><code>GET /api/profile</code> dengan header <code>Authorization: Bearer &lt;token&gt;</code></li>"
                    "<li><code>PUT /api/profile</code> untuk memperbarui <code>display_name</code> dan <code>note</code></li>"
                    "<li><code>GET /api/admin/export</code> khusus role <code>admin</code></li>"
                    "</ul></div>",
                ),
                "text/html; charset=utf-8",
            )
            return
        if path == "/api/profile":
            username = self._auth_user()
            if username is None:
                self._json(401, {"error": "unauthorized"})
                return
            with LOCK:
                profile = dict(PROFILES[username])
            self._json(200, public_profile(profile))
            return
        if path == "/api/admin/export":
            username = self._auth_user()
            if username is None:
                self._json(401, {"error": "unauthorized"})
                return
            with LOCK:
                role = PROFILES[username]["role"]
            if role != "admin":
                self._json(403, {"error": "admin_role_required", "role": role})
                return
            self._json(200, {"export": "member-ledger", "flag": FLAG})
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
            profile = PROFILES.get(username)
            valid = profile is not None and profile["password"] == password
            token = secrets.token_urlsafe(24)
            if valid:
                SESSIONS[token] = username
        if not valid:
            self._json(401, {"error": "invalid_credentials"})
            return
        self._json(200, {"token": token, "user": public_profile(profile)})

    def do_PUT(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path != "/api/profile":
            self._json(404, {"error": "not_found"})
            return
        username = self._auth_user()
        if username is None:
            self._json(401, {"error": "unauthorized"})
            return
        payload = self._body_json()
        # Intentionally vulnerable: role is accepted from the same payload as normal fields.
        updatable = {"display_name", "note", "role"}
        with LOCK:
            profile = PROFILES[username]
            for key, value in payload.items():
                if key in updatable:
                    profile[key] = str(value)[:160]
            updated = dict(profile)
        self._json(200, {"status": "updated", "user": public_profile(updated)})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
