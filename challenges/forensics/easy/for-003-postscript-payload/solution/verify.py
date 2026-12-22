"""Verify FOR-003: carve the ZIP appended after the PNG IEND chunk."""

from __future__ import annotations

import io
import struct
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "handbook.png"
NOTE = ROOT / "public" / "intake.txt"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def png_end_offset(data: bytes) -> int:
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("not a PNG file")
    offset = len(PNG_SIGNATURE)
    while offset + 12 <= len(data):
        (length,) = struct.unpack(">I", data[offset : offset + 4])
        kind = data[offset + 4 : offset + 8]
        body = data[offset + 8 : offset + 8 + length]
        (crc,) = struct.unpack(">I", data[offset + 8 + length : offset + 12 + length])
        if zlib.crc32(kind + body) & 0xFFFFFFFF != crc:
            raise ValueError("PNG CRC mismatch")
        offset += 12 + length
        if kind == b"IEND":
            return offset
    raise ValueError("IEND chunk not found")


def extract_flag() -> str:
    if not NOTE.is_file() or "appended" not in NOTE.read_text(encoding="utf-8"):
        raise ValueError("intake note is missing or incomplete")
    data = ARTIFACT.read_bytes()
    end = png_end_offset(data)
    carved = data[end:]
    if not carved.startswith(b"PK\x03\x04"):
        raise ValueError("no ZIP local header after IEND")
    with zipfile.ZipFile(io.BytesIO(carved)) as archive:
        names = archive.namelist()
        if "recovery/audit.txt" not in names:
            raise ValueError("recovery/audit.txt not found in carved archive")
        text = archive.read("recovery/audit.txt").decode("utf-8")
    values: dict[str, str] = {}
    for line in text.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    if not values.get("job") or not values.get("lot"):
        raise ValueError("job or lot field missing from audit log")
    return f"LKS{{{values['job'].lower()}_{values['lot'].lower()}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
