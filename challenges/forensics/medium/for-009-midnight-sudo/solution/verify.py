"""Verify FOR-009: correlate failed SSH passwords, successful login, and useradd in syslog."""

from __future__ import annotations

import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
AUTH = PUBLIC / "auth.log"
SYSLOG = PUBLIC / "syslog"
TRIAGE = PUBLIC / "triage.txt"
PATTERN = (
    r"^(?P<stamp>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+\S+\s+sshd\[\d+\]:\s+"
    r"(?P<event>Failed password for|Accepted (?:password|publickey) for)\s+(?:invalid user\s+)?"
    r"(?P<user>\S+)\s+from\s+(?P<ip>\S+)\s+port\s+\d+"
)


def parse_stamp(stamp: str) -> datetime:
    return datetime.strptime(f"2026 {stamp}", "%Y %b %d %H:%M:%S")


def extract_flag() -> str:
    if not TRIAGE.is_file() or "new local account" not in TRIAGE.read_text(encoding="utf-8"):
        raise ValueError("triage note is missing or incomplete")
    failures: Counter[str] = Counter()
    accepted: list[tuple[datetime, str, str]] = []
    for line in AUTH.read_text(encoding="utf-8").splitlines():
        match = re.match(PATTERN, line.strip())
        if not match:
            continue
        if match.group("event").startswith("Failed"):
            failures[match.group("ip")] += 1
        else:
            accepted.append((parse_stamp(match.group("stamp")), match.group("user"), match.group("ip")))
    if not accepted:
        raise ValueError("no successful SSH logins found")
    attacker = None
    for when, user, ip in sorted(accepted):
        if failures[ip] >= 5:
            attacker = (when, user, ip)
            break
    if attacker is None:
        raise ValueError("no IP with >=5 failures followed by a successful login")
    accepted_at, compromised_user, attacker_ip = attacker

    created_account = None
    new_user_pattern = re.compile(
        r"^(?P<stamp>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+\S+\s+useradd\[\d+\]:\s+new user:\s+name=([^,\s]+),"
    )
    for line in SYSLOG.read_text(encoding="utf-8").splitlines():
        match = new_user_pattern.match(line.strip())
        if not match:
            continue
        when = parse_stamp(match.group("stamp"))
        if when >= accepted_at and created_account is None:
            created_account = match.group(2)
    if created_account is None:
        raise ValueError("no new user account found after the suspicious login")
    sudo_pattern = re.compile(
        r"sudo:\s+" + re.escape(compromised_user) + r"\s+:.*COMMAND=/usr/sbin/useradd.*"
    )
    if not any(sudo_pattern.search(line) for line in SYSLOG.read_text(encoding="utf-8").splitlines()):
        raise ValueError("no sudo useradd from the compromised account")
    return f"LKS{{{attacker_ip}_{compromised_user}_{created_account}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
