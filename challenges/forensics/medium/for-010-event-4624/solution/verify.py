"""Verify FOR-010: parse the Windows Event Log XML export and correlate 4625/4624/4688."""

from __future__ import annotations

import base64
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "security_events.xml"
README = ROOT / "public" / "README.txt"


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_events(data: bytes) -> list[dict]:
    root = ET.fromstring(data)
    events: list[dict] = []
    for element in root.iter():
        if local_name(element.tag) != "Event":
            continue
        record: dict[str, str] = {"EventID": "", "SystemTime": ""}
        for child in element.iter():
            name = local_name(child.tag)
            if name == "EventID" and child.text:
                record["EventID"] = child.text.strip()
            elif name == "TimeCreated":
                record["SystemTime"] = child.attrib.get("SystemTime", "")
            elif name == "Data":
                key = child.attrib.get("Name")
                if key:
                    record[key] = (child.text or "").strip()
        events.append(record)
    return events


def extract_flag() -> str:
    if not README.is_file() or "SubjectLogonId" not in README.read_text(encoding="utf-8"):
        raise ValueError("README is missing or incomplete")
    events = parse_events(ARTIFACT.read_bytes())
    if len(events) < 10:
        raise ValueError("event export is incomplete")
    failures: Counter[str] = Counter()
    for event in sorted(events, key=lambda item: item["SystemTime"]):
        if event["EventID"] == "4625":
            failures[event.get("IpAddress", "")] += 1
        if event["EventID"] == "4624" and event.get("LogonType") == "10":
            ip = event.get("IpAddress", "")
            if failures[ip] < 5:
                continue
            username = event.get("TargetUserName", "")
            logon_id = event.get("TargetLogonId", "")
            if not username or not logon_id:
                continue
            for process in events:
                if process["EventID"] != "4688" or process.get("SubjectLogonId") != logon_id:
                    continue
                command = process.get("CommandLine", "")
                match = re.search(r"-enc(?:odedcommand)?\s+([A-Za-z0-9+/=]+)", command)
                if not match:
                    continue
                try:
                    decoded = base64.b64decode(match.group(1), validate=True).decode("utf-8")
                except (ValueError, UnicodeDecodeError):
                    continue
                marker_match = re.search(r"marker=([A-Za-z0-9_-]+)", decoded)
                if not marker_match:
                    continue
                marker = marker_match.group(1).lower()
                return f"LKS{{{ip}_{username}_{marker}}}"
            raise ValueError("no linked 4688 encoded PowerShell process for the attacker logon")
    raise ValueError("no successful remote interactive logon after a password spray")


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
