"""WEB-012 Polyglot Avatar lab service (intentionally vulnerable, isolated)."""

from __future__ import annotations

import html
import os
import subprocess
import sys
import urllib.parse
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FLAG = os.environ.get("LAB_FLAG", "")
if not FLAG.startswith("LKS{"):
    print("LAB_FLAG belum diisi. Jalankan lab lewat scripts/lab_manager.py.", file=sys.stderr)
    raise SystemExit(1)

UPLOAD_DIR = Path("/srv/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

STYLE = """
body{margin:0;background:#0b1220;color:#e6eefb;font:16px/1.6 system-ui,sans-serif}
main{max-width:760px;margin:48px auto;padding:28px;background:#111b2e;border:1px solid #24344f;border-radius:16px}
h1{margin-top:0;font-size:1.8rem}a{color:#4ff0c0}code,pre{font-family:ui-monospace,Consolas,monospace;background:#08101d;padding:2px 6px;border-radius:6px}
pre{padding:12px;overflow:auto}.muted{color:#8fa3bd}.card{padding:14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:14px 0}
button{padding:10px 16px;border:0;border-radius:9px;background:#4ff0c0;color:#042119;font-weight:700;cursor:pointer;margin-top:10px}
"""


def page(title: str, content: str) -> bytes:
    return (
        f"<!doctype html><html lang='id'><head><meta charset='utf-8'><title>{title}</title>"
        f"<style>{STYLE}</style></head><body><main>{content}</main></body></html>"
    ).encode("utf-8")


def parse_upload(content_type: str, raw: bytes):
    header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8")
    message = BytesParser(policy=policy.default).parsebytes(header + raw)
    for part in message.iter_parts():
        if part.get_content_disposition() != "form-data":
            continue
        return part.get_filename(), part.get_content_type(), part.get_payload(decode=True) or b""
    return None, None, b""


class Handler(BaseHTTPRequestHandler):
    server_version = "AvatarForge/1.0"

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

    def _home(self, message: str = "") -> bytes:
        notice = f"<div class='card'>{html.escape(message)}</div>" if message else ""
        return page(
            "Avatar Forge",
            "<h1>Avatar Forge</h1><p class='muted'>Pengelola avatar pengguna (simulasi).</p>"
            "<div class='card'><p>Kebijakan upload: server hanya menerima file dengan "
            "header <code>Content-Type: image/png</code>.</p>"
            "<p>Setelah diunggah, file dapat diakses di <code>/uploads/&lt;nama-file&gt;</code>.</p></div>"
            f"{notice}<form method='post' action='/upload' enctype='multipart/form-data'>"
            "<label>Pilih file avatar<input type='file' name='file' required></label><br>"
            "<button type='submit'>Upload avatar</button></form>",
        )

    def do_GET(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path == "/":
            self._send(200, self._home())
            return
        if path.startswith("/uploads/"):
            name = urllib.parse.unquote(path[len("/uploads/"):])
            if not name or "/" in name or "\\" in name or name in {".", ".."} or "\x00" in name:
                self._send(400, page("400", "<h1>Nama file tidak valid</h1>"))
                return
            target = UPLOAD_DIR / name
            if not target.is_file():
                self._send(404, page("404", "<h1>File tidak ditemukan</h1><p><a href='/'>Beranda</a></p>"))
                return
            if name.endswith(".py"):
                # Intentionally vulnerable: uploaded .py files are executed for "preview".
                env = {
                    "PATH": os.environ.get("PATH", ""),
                    "LAB_FLAG": os.environ.get("LAB_FLAG", ""),
                    "PYTHONDONTWRITEBYTECODE": "1",
                }
                try:
                    proc = subprocess.run(
                        [sys.executable, "-I", str(target)],
                        capture_output=True,
                        timeout=3,
                        env=env,
                    )
                    output = proc.stdout + proc.stderr
                except subprocess.TimeoutExpired:
                    output = b"Preview timeout."
                self._send(200, output, "text/plain; charset=utf-8")
                return
            self._send(200, target.read_bytes(), "application/octet-stream")
            return
        self._send(404, page("404", "<h1>404</h1><p>Halaman tidak ditemukan.</p>"))

    def do_POST(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path != "/upload":
            self._send(404, page("404", "<h1>404</h1><p>Halaman tidak ditemukan.</p>"))
            return
        content_type = self.headers.get("Content-Type", "")
        if not content_type.lower().startswith("multipart/form-data"):
            self._send(400, self._home("Content-Type harus multipart/form-data."))
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0 or length > 65536:
            self._send(413, self._home("Ukuran upload tidak valid."))
            return

        filename, part_type, payload = parse_upload(content_type, self.rfile.read(length))
        if not filename:
            self._send(400, self._home("File tidak ditemukan pada request."))
            return
        # Intentionally vulnerable: trusts only the declared MIME type and keeps the extension.
        if part_type != "image/png":
            self._send(400, self._home("Ditolak: Content-Type file harus image/png."))
            return

        safe_name = os.path.basename(filename.replace("\\", "/"))
        if not safe_name or safe_name in {".", ".."} or len(safe_name) > 80:
            self._send(400, self._home("Nama file tidak valid."))
            return
        try:
            (UPLOAD_DIR / safe_name).write_bytes(payload)
        except OSError:
            self._send(500, self._home("Gagal menyimpan file."))
            return
        self._send(
            200,
            self._home(f"Upload berhasil: /uploads/{safe_name}"),
        )


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
