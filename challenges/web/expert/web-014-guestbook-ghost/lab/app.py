"""WEB-014 Guestbook Ghost lab service (intentionally vulnerable, isolated)."""

from __future__ import annotations

import html
import json
import os
import re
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
NOTES: list[dict[str, str]] = [
    {
        "author": "tamu",
        "text": "Selamat datang di guestbook latihan. Tulis pesan untuk operator.",
    }
]
COLLECTED: list[str] = []
SCRIPT_TAG = re.compile(r"<script\b[^>]*>.*?</script\s*>", re.IGNORECASE | re.DOTALL)

STYLE = """
body{margin:0;background:#0b1220;color:#e6eefb;font:16px/1.6 system-ui,sans-serif}
main{max-width:820px;margin:48px auto;padding:28px;background:#111b2e;border:1px solid #24344f;border-radius:16px}
h1{margin-top:0;font-size:1.8rem}a{color:#4ff0c0}code,pre{font-family:ui-monospace,Consolas,monospace;background:#08101d;padding:2px 6px;border-radius:6px}
pre{padding:12px;overflow:auto}.muted{color:#8fa3bd}.card{padding:14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:14px 0}
input,textarea{width:100%;box-sizing:border-box;padding:9px 11px;margin:4px 0 14px;border:1px solid #2d4262;border-radius:9px;background:#08101d;color:#e6eefb}
textarea{min-height:100px;resize:vertical}
button{padding:10px 16px;border:0;border-radius:9px;background:#4ff0c0;color:#042119;font-weight:700;cursor:pointer}
.note{padding:12px 14px;border:1px solid #24344f;border-radius:12px;background:#0c1525;margin:12px 0}
.note .meta{font-size:.85rem;color:#8fa3bd;margin-bottom:6px}
"""


def guestbook_page() -> bytes:
    body = (
        "<!doctype html><html lang='id'><head><meta charset='utf-8'><title>Guestbook</title>"
        f"<style>{STYLE}</style></head><body><main>"
        "<h1>Guestbook</h1><p class='muted'>Tinggalkan pesan untuk operator. Pesan ditampilkan "
        "kembali di halaman ini.</p>"
        "<form id='note-form'><label>Pesan<textarea id='note-text' maxlength='600' required></textarea></label>"
        "<button type='submit'>Kirim pesan</button></form><p id='status' class='muted'></p>"
        "<h2>Pesan terbaru</h2><div id='notes'></div>"
        "<script>"
        "async function loadNotes(){"
        "const res=await fetch('/api/notes');const notes=await res.json();"
        "const box=document.getElementById('notes');box.innerHTML='';"
        "for(const note of notes){const item=document.createElement('div');item.className='note';"
        "const meta=document.createElement('div');meta.className='meta';meta.textContent='tamu';"
        "const content=document.createElement('div');content.className='body';content.innerHTML=note.text;"
        "item.appendChild(meta);item.appendChild(content);box.appendChild(item);}"
        "}"
        "document.getElementById('note-form').addEventListener('submit',async function(event){"
        "event.preventDefault();const text=document.getElementById('note-text').value;"
        "const res=await fetch('/api/notes',{method:'POST',headers:{'Content-Type':'application/json'},"
        "body:JSON.stringify({text:text})});"
        "document.getElementById('status').textContent=res.ok?'Pesan terkirim.':'Pesan ditolak.';"
        "if(res.ok){document.getElementById('note-text').value='';await loadNotes();}});"
        "loadNotes();"
        "</script></main></body></html>"
    )
    return body.encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    server_version = "GuestbookLab/1.0"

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

    def _json(self, status: int, payload) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")

    def _body_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(min(max(length, 0), 16384))
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {}

    def _is_admin(self) -> bool:
        jar = cookies.SimpleCookie()
        try:
            jar.load(self.headers.get("Cookie", ""))
        except cookies.CookieError:
            return False
        morsel = jar.get("admin")
        return morsel is not None and morsel.value == "yes"

    def do_GET(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path == "/":
            self._send(
                200,
                (
                    "<!doctype html><html lang='id'><head><meta charset='utf-8'><title>Guestbook Ghost</title>"
                    f"<style>{STYLE}</style></head><body><main><h1>Guestbook Ghost</h1>"
                    "<p class='muted'>Aplikasi guestbook internal (simulasi).</p>"
                    "<div class='card'><p><a href='/guestbook'>Buka guestbook</a></p>"
                    "<p>Pesan disimpan lewat <code>/api/notes</code> dan ditampilkan di <code>/guestbook</code>.</p>"
                    "<p>Operator meninjau guestbook memakai bot admin. Data yang dikirim ke "
                    "<code>/api/collect</code> dapat dilihat lewat GET endpoint yang sama.</p></div>"
                    "</main></body></html>"
                ).encode("utf-8"),
            )
            return
        if path == "/guestbook":
            self._send(200, guestbook_page())
            return
        if path == "/api/notes":
            with LOCK:
                notes = list(NOTES)
            self._json(200, notes)
            return
        if path == "/api/admin/flag":
            if not self._is_admin():
                self._json(403, {"error": "admin_only"})
                return
            self._send(200, FLAG.encode("utf-8"), "text/plain; charset=utf-8")
            return
        if path == "/api/collect":
            with LOCK:
                items = list(COLLECTED)
            self._json(200, {"items": items})
            return
        self._send(404, b"<!doctype html><html><body><h1>404</h1></body></html>")

    def do_POST(self) -> None:  # noqa: N802
        path = urllib.parse.urlsplit(self.path).path
        if path == "/api/notes":
            payload = self._body_json()
            raw_text = payload.get("text", "")
            if not isinstance(raw_text, str):
                self._json(400, {"error": "invalid_text"})
                return
            text = raw_text.strip()
            if not text or len(text) > 600:
                self._json(400, {"error": "text_required_max_600"})
                return
            # Intentionally vulnerable: only <script> tags are removed; other HTML/event handlers remain.
            stored = SCRIPT_TAG.sub("", text).strip()
            if not stored:
                self._json(400, {"error": "empty_after_filter"})
                return
            note = {"author": "tamu", "text": stored}
            with LOCK:
                NOTES.append(note)
                if len(NOTES) > 50:
                    del NOTES[1 : len(NOTES) - 49]
            self._json(201, note)
            return
        if path == "/api/collect":
            payload = self._body_json()
            value = payload.get("value", "")
            if not isinstance(value, str):
                self._json(400, {"error": "invalid_value"})
                return
            value = value.strip()[:500]
            if not value:
                self._json(400, {"error": "value_required"})
                return
            with LOCK:
                COLLECTED.append(value)
                if len(COLLECTED) > 100:
                    del COLLECTED[: len(COLLECTED) - 100]
            self._json(200, {"stored": True})
            return
        self._json(404, {"error": "not_found"})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
