"""Verify FOR-014: normalize login (WIB), browser visit (Chrome time), and XML process (UTC) to UTC."""

from __future__ import annotations

import re
import sqlite3
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
AUTH = PUBLIC / "auth.log"
EVENTS = PUBLIC / "events_export.xml"
HISTORY = PUBLIC / "History"
NOTE = PUBLIC / "site_note.txt"


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def chrome_to_utc(value: int) -> datetime:
    return datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=int(value))


def extract_flag() -> str:
    if not NOTE.is_file() or "WIB (UTC+7)" not in NOTE.read_text(encoding="utf-8"):
        raise ValueError("site note is missing or incomplete")

    # 1. auth.log: host local time is WIB (UTC+7); year is 2026.
    accepted_pattern = re.compile(
        r"^(?P<stamp>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+\S+\s+sshd\[\d+\]:\s+"
        r"Accepted (?:password|publickey) for fajar from \S+ port \d+"
    )
    logins = []
    for line in AUTH.read_text(encoding="utf-8").splitlines():
        match = accepted_pattern.match(line.strip())
        if match:
            local = datetime.strptime(f"2026 {match.group('stamp')}", "%Y %b %d %H:%M:%S")
            logins.append(local - timedelta(hours=7))
    if len(logins) != 1:
        raise ValueError(f"expected one accepted login for fajar, found {len(logins)}")
    login_utc = logins[0]

    # 2. Browser History: Chrome/WebKit microseconds since 1601-01-01 UTC.
    connection = sqlite3.connect(f"file:{HISTORY.as_posix()}?mode=ro", uri=True)
    try:
        rows = connection.execute(
            "SELECT u.url, v.visit_time FROM urls u JOIN visits v ON v.url = u.id "
            "WHERE u.url LIKE '%vault.internal.example/export%'"
        ).fetchall()
    finally:
        connection.close()
    if len(rows) != 1:
        raise ValueError(f"expected one Vault export visit, found {len(rows)}")
    visit_utc = chrome_to_utc(int(rows[0][1]))

    # 3. Windows event XML: SystemTime is already UTC.
    root = ET.fromstring(EVENTS.read_bytes())
    process_times: list[datetime] = []
    for event in root.iter():
        if local_name(event.tag) != "Event":
            continue
        event_id = ""
        when = ""
        record: dict[str, str] = {}
        for child in event.iter():
            name = local_name(child.tag)
            if name == "EventID" and child.text:
                event_id = child.text.strip()
            elif name == "TimeCreated":
                when = child.attrib.get("SystemTime", "")
            elif name == "Data" and child.attrib.get("Name"):
                record[child.attrib["Name"]] = (child.text or "").strip()
        if event_id != "4688" or record.get("SubjectUserName") != "fajar":
            continue
        if "7z" not in record.get("CommandLine", "").lower():
            continue
        parsed = datetime.strptime(when, "%Y-%m-%dT%H:%M:%S.%fZ")
        process_times.append(parsed)
    if len(process_times) != 1:
        raise ValueError(f"expected one 7z.exe process for fajar, found {len(process_times)}")

    fmt = "%Y%m%dT%H%M%SZ"
    return f"LKS{{{login_utc.strftime(fmt)}_{visit_utc.strftime(fmt)}_{process_times[0].strftime(fmt)}_fajar}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
