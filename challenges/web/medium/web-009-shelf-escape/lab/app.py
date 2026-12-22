"""WEB-009 Shelf Escape lab service (intentionally vulnerable, isolated)."""

from __future__ import annotations

import html
import os
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FLAG = os.environ.get("LAB_FLAG", "")
if not FLAG.startswith("LKS{"):
    print("LAB_FLAG belum diisi. Jalankan lab lewat scripts/lab_manager.py.", file=sys.stderr)
    raise SystemExit(1)

WEB_ROOT = Path("/srv/www")
SECRET_DIR = Path("/srv/secret")


def prepare_files() -> None:
    (WEB_ROOT / "manuals").mkdir(parents=True, exist_ok=True)
    (WEB_ROOT / "welcome.txt").write_text(
        "Selamat datang di File Shelf.\n"
        "Gunakan /download?file=welcome.txt untuk membaca file.\n"
        "Panduan tersedia di manuals/guide.txt.\n",
        encoding="utf-8",
    )
    (WEB_ROOT / "manuals" / "guide.txt").write_text(
        "PANDUAN FILE SHELF\n"
        "==================\n"
        "1. File publik disimpan di direktori web root.\n"
        "2. Parameter file menggabungkan nama file dengan web root.\n"
        "3. Hanya file di bawah web root yang seharusnya dapat diakses.\n",
        encoding="utf-8",
    )
    SECRET_DIR.mkdir(parents=True, exist_ok=True)
    (SECRET_DIR / "flag.txt").write_text(FLAG + "\n", encoding="utf-8")


prepare_files()

STYLE = """
body{margin:0;background:#0b1220;color:#e6eefb;font:16px/1.6 system-ui,sans-serif}
main{max-width:760px;margin:48px auto;padding:28px;background:#111b2e;border:1px solid #24344f;border-radius:16px}
h1{margin-top:0;font-size:1.8rem}a{color:#4ff0c0}code,pre{font-family:ui-monospace,Consolas,monospace;background:#08101d;padding:2px 6px;border-radius:6px}
pre{padding:12px;overflow:auto}.muted{color:#8fa3bd}.card{padding:14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:14px 0}
"""


def page(title: str, content: str) -> bytes:
    return (
        f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>{title}</title>"
        f"<style>{STYLE}</style></head><body><main>{content}</main></body></html>"
    ).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    server_version = "ShelfServer/1.0"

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

    def do_GET(self) -> None:  # noqa: N802
        parts = urllib.parse.urlsplit(self.path)
        if parts.path == "/":
            self._send(
                200,
                page(
                    "File Shelf",
                    "<h1>File Shelf</h1><p class='muted'>Repositori dokumen internal (simulasi).</p>"
                    "<div class='card'><p>Dokumen tersedia:</p><ul>"
                    "<li><a href='/download?file=welcome.txt'>welcome.txt</a></li>"
                    "<li><a href='/download?file=manuals/guide.txt'>manuals/guide.txt</a></li>"
                    "</ul><p>Format: <code>/download?file=&lt;nama-file&gt;</code></p></div>",
                ),
            )
            return
        if parts.path == "/download":
            query = urllib.parse.parse_qs(parts.query)
            name = query.get("file", [""])[0]
            if not name or "\x00" in name:
                self._send(400, page("400", "<h1>400</h1><p>Parameter file wajib diisi.</p>"))
                return
            # Intentionally vulnerable: joins user input and reads the resolved path.
            target = os.path.join(str(WEB_ROOT), name)
            try:
                data = Path(target).read_bytes()
            except (FileNotFoundError, IsADirectoryError, PermissionError, OSError):
                self._send(404, page("404", "<h1>File tidak ditemukan</h1><p><a href='/'>Kembali</a></p>"))
                return
            content_type = "text/plain; charset=utf-8" if target.endswith(".txt") else "application/octet-stream"
            self._send(200, data, content_type)
            return
        self._send(404, page("404", "<h1>404</h1><p>Halaman tidak ditemukan.</p><p><a href='/'>Beranda</a></p>"))


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
