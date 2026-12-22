"""Verify CRY-003: decode the hexadecimal payload and extract the audit token."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "transmission.txt"


def extract_flag() -> str:
    raw = ARTIFACT.read_text(encoding="utf-8")
    marker = "payload_hex:"
    if marker not in raw:
        raise ValueError("payload_hex field is missing")
    lines = [line.strip() for line in raw.split(marker, 1)[1].splitlines() if line.strip()]
    if not lines:
        raise ValueError("payload_hex value is missing")
    payload = bytes.fromhex(lines[0])
    plaintext = payload.decode("utf-8")
    if "encoding is not encryption" not in plaintext:
        raise ValueError("decoded payload is not the expected message")
    found = re.search(r"audit token:\s*([a-z0-9_]+)\.", plaintext)
    if not found:
        raise ValueError("audit token is missing")
    return f"LKS{{hex_{found.group(1)}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
