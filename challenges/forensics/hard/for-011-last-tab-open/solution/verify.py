"""Verify FOR-011: query Chrome History SQLite, find the script download, and correlate the search."""

from __future__ import annotations

import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "History"
NOTE = ROOT / "public" / "browser_note.txt"


def chrome_to_utc(value: int) -> datetime:
    return datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=int(value))


def extract_flag() -> str:
    if not NOTE.is_file() or "keyword_search_terms" not in NOTE.read_text(encoding="utf-8"):
        raise ValueError("browser note is missing or incomplete")
    if not ARTIFACT.is_file():
        raise ValueError("History database not found")
    connection = sqlite3.connect(f"file:{ARTIFACT.as_posix()}?mode=ro", uri=True)
    try:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        required = {"urls", "visits", "downloads", "keyword_search_terms"}
        if not required <= tables:
            raise ValueError("History database schema is incomplete")
        downloads = connection.execute(
            "SELECT id, target_path, start_time, tab_url, state, mime_type FROM downloads WHERE state = 1 ORDER BY start_time"
        ).fetchall()
        scripts = [row for row in downloads if str(row[1]).lower().endswith(".ps1")]
        if len(scripts) != 1:
            raise ValueError(f"expected one complete .ps1 download, found {len(scripts)}")
        download_id, target_path, start_time, tab_url, _state, mime = scripts[0]
        if str(mime) != "application/octet-stream":
            raise ValueError("script download MIME type is not binary")
        if int(download_id) == 1:
            raise ValueError("picked the decoy PDF download")
        host = urlparse(str(tab_url)).hostname or ""
        if not host:
            raise ValueError("download tab_url has no host")
        search = connection.execute(
            "SELECT k.term, v.visit_time FROM keyword_search_terms k "
            "JOIN urls u ON u.id = k.url_id JOIN visits v ON v.url = u.id "
            "WHERE v.visit_time <= ? ORDER BY v.visit_time DESC LIMIT 1",
            (int(start_time),),
        ).fetchone()
        if search is None:
            raise ValueError("no web search found before the download")
        term_raw, term_time = search
        if int(term_time) > int(start_time):
            raise ValueError("search correlation order is wrong")
        term = "_".join(str(term_raw).strip().lower().split())
        stamp = chrome_to_utc(int(start_time)).strftime("%Y%m%dT%H%M%SZ")
        return f"LKS{{{term}_{host}_{stamp}}}"
    finally:
        connection.close()


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
