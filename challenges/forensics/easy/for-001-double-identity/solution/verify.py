"""Verify FOR-001: identify the real PNG container and read its tEXt chunks."""

from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "field_sample.jpg"
NOTE = ROOT / "public" / "triage_note.txt"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read_text_chunks(data: bytes) -> dict[str, str]:
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("file signature is not PNG")
    if data.startswith(b"\xff\xd8\xff"):
        raise ValueError("file is a JPEG, not the PNG container")
    offset = len(PNG_SIGNATURE)
    chunks: list[str] = []
    texts: dict[str, str] = {}
    while offset + 12 <= len(data):
        (length,) = struct.unpack(">I", data[offset : offset + 4])
        kind = data[offset + 4 : offset + 8]
        body = data[offset + 8 : offset + 8 + length]
        (crc,) = struct.unpack(">I", data[offset + 8 + length : offset + 12 + length])
        if zlib.crc32(kind + body) & 0xFFFFFFFF != crc:
            raise ValueError(f"CRC mismatch in chunk {kind!r}")
        chunks.append(kind.decode("ascii", "replace"))
        if kind == b"tEXt":
            keyword, _, value = body.partition(b"\x00")
            texts[keyword.decode("latin-1")] = value.decode("latin-1")
        offset += 12 + length
        if kind == b"IEND":
            break
    if "IHDR" not in chunks or "IEND" not in chunks:
        raise ValueError("PNG is missing IHDR or IEND")
    return texts


def extract_flag() -> str:
    if not NOTE.is_file() or "container format" not in NOTE.read_text(encoding="utf-8"):
        raise ValueError("triage note is missing or incomplete")
    texts = read_text_chunks(ARTIFACT.read_bytes())
    asset = texts.get("Asset", "").strip().lower()
    custodian = texts.get("Custodian", "").strip().lower()
    if not asset or not custodian:
        raise ValueError("required tEXt chunks are missing")
    return f"LKS{{png_{asset}_{custodian}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
