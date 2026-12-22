"""Verify CRY-005: peel two Base64 layers and one hexadecimal layer."""

from __future__ import annotations

import base64
import binascii
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "wrapped_blob.txt"


def extract_flag() -> str:
    raw = ARTIFACT.read_text(encoding="utf-8")
    marker = "value="
    if marker not in raw:
        raise ValueError("value= field is missing")
    value = raw.split(marker, 1)[1].strip()
    if not value or any(ch.isspace() for ch in value):
        raise ValueError("wrapped value is malformed")
    try:
        first = base64.b64decode(value, validate=True).decode("ascii")
        second = base64.b64decode(first, validate=True).decode("ascii")
        payload = bytes.fromhex(second).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
        raise ValueError("encoding layers could not be decoded") from exc
    found = re.search(r"^layered word:\s*([a-z0-9_]+)$", payload)
    if not found:
        raise ValueError("layered word is missing")
    return f"LKS{{base64_{found.group(1)}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
