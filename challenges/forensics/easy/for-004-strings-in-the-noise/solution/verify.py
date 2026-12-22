"""Verify FOR-004: parse the binary markers and XOR-decode both records."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "sensor_dump.bin"
README = ROOT / "public" / "readme.txt"


def read_record(data: bytes, marker: bytes, key: int) -> str:
    position = data.find(marker)
    if position < 0:
        raise ValueError(f"marker {marker.decode()} not found")
    start = position + len(marker)
    if start >= len(data):
        raise ValueError("truncated record header")
    length = data[start]
    payload = data[start + 1 : start + 1 + length]
    if len(payload) != length:
        raise ValueError("truncated record payload")
    decoded = bytes(byte ^ key for byte in payload)
    if not decoded or not all(32 <= byte < 127 for byte in decoded):
        raise ValueError("decoded record is not printable ASCII")
    return decoded.decode("ascii")


def extract_flag() -> str:
    if not README.is_file() or "MARK-R1:" not in README.read_text(encoding="utf-8"):
        raise ValueError("readme is missing or incomplete")
    data = ARTIFACT.read_bytes()
    if not data.startswith(b"FWDMP01"):
        raise ValueError("unexpected firmware dump magic")
    match = re.search(rb"KEY=0x([0-9A-Fa-f]{2})", data)
    if not match:
        raise ValueError("KEY marker not found")
    key = int(match.group(1), 16)
    first = read_record(data, b"MARK-R1:", key)
    second = read_record(data, b"MARK-R2:", key)
    if b"END" not in data:
        raise ValueError("END marker not found")
    return f"LKS{{{first}_{second}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
