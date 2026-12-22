"""WEB-013 Debug Door Left Open lab service (intentionally vulnerable, isolated)."""

from __future__ import annotations

import html
import json
import os
import secrets
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FLAG = os.environ.get("LAB_FLAG", "")
if not FLAG.startswith("LKS{"):
    print("LAB_FLAG belum diisi. Jalankan lab lewat scripts/lab_manager.py.", file=sys.stderr)
    raise SystemExit(1)

SUPPORT_TOKEN = "lks-support-" + secrets.token_hex(8)

CONFIG_BACKUP = f"""# status-portal config backup (staging)
service=status-portal
environment=staging
listen=0.0.0.0:8080

# Legacy debug bridge (should be removed before production)
debug_endpoint=/debug
debug_trusted_proxy=127.0.0.1
debug_response_header=X-Support-Token
debug_returns=support_token

# Internal export used by support tooling
internal_export=/internal/support/export
export_requires_header=X-Support-Token
export_requires_forwarded_for=127.0.0.1
"""

STYLE = """
body{margin:0;background:#0b1220;color:#e6eefb;font:16px/1.6 system-ui,sans-serif}
main{max-width:780px;margin:48px auto;padding:28px;background:#111b2e;border:1px solid #24344f;border-radius:16px}
h1{margin-top:0;font-size:1.8rem}a{color:#4ff0c0}code,pre{font-family:ui-monospace,Consolas,monospace;background:#08101d;padding:2px 6px;border-radius:6px}
pre{padding:12px;overflow:auto}.muted{color:#8fa3bd}.card{padding:14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:14px 0}
"""


def page(title: str, content: str) -> bytes:
    return (
        f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>{title}</title>"
        f"<style>{STYLE}</style></head><body><main>{content}</main></body></html>"
    ).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    server_version = "StatusPortal/1.0"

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

    def _json(self, status: int, payload: dict) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")

    def _from_loopback_proxy(self) -> bool:
        forwarded = self.headers.get("X-Forwarded-For", "")
        return forwarded.split(",")[0].strip() == "127.0.0.1"

    def do_GET(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path == "/":
            self._send(
                200,
                page(
                    "Status Portal",
                    "<h1>Status Portal</h1><p class='muted'>Halaman status layanan internal (simulasi).</p>"
                    "<div class='card'><p>Status layanan: <a href='/status'>/status</a></p>"
                    "<p>Untuk mesin pencari: lihat <a href='/robots.txt'>/robots.txt</a></p></div>",
                ),
            )
            return
        if path == "/status":
            self._json(200, {"status": "ok", "service": "status-portal", "environment": "staging"})
            return
        if path == "/robots.txt":
            self._send(
                200,
                b"User-agent: *\nDisallow: /internal/\nDisallow: /debug\n",
                "text/plain; charset=utf-8",
            )
            return
        if path == "/internal/":
            self._send(
                200,
                page(
                    "Internal Index",
                    "<h1>Internal Directory</h1><ul>"
                    "<li><a href='/internal/config.backup'>config.backup</a></li>"
                    "<li><a href='/internal/runbook.txt'>runbook.txt</a></li>"
                    "</ul>",
                ),
            )
            return
        if path == "/internal/config.backup":
            self._send(200, CONFIG_BACKUP.encode("utf-8"), "text/plain; charset=utf-8")
            return
        if path == "/internal/runbook.txt":
            self._send(
                200,
                (
                    "RUNBOOK STAGING\n"
                    "================\n"
                    "1. Cek /status untuk health check.\n"
                    "2. Jangan bagikan config.backup ke pihak eksternal.\n"
                    "3. Endpoint debug hanya boleh dipanggil dari reverse proxy lokal.\n"
                ).encode("utf-8"),
                "text/plain; charset=utf-8",
            )
            return
        if path == "/debug":
            if not self._from_loopback_proxy():
                self._json(403, {"error": "debug_only_from_trusted_proxy"})
                return
            self._json(
                200,
                {
                    "debug": True,
                    "service": "status-portal",
                    "support_token": SUPPORT_TOKEN,
                    "note": "Kirim token ini ke endpoint export staf.",
                },
            )
            return
        if path == "/internal/support/export":
            if not self._from_loopback_proxy():
                self._json(403, {"error": "trusted_proxy_required"})
                return
            provided = self.headers.get("X-Support-Token", "")
            if not provided or not secrets.compare_digest(provided, SUPPORT_TOKEN):
                self._json(403, {"error": "support_token_required"})
                return
            self._json(200, {"export": "support-bundle", "flag": FLAG})
            return
        self._send(404, page("404", "<h1>404</h1><p>Halaman tidak ditemukan.</p>"))


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
