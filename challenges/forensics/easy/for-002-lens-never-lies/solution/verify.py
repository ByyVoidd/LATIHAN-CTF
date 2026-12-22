"""Verify FOR-002: parse EXIF from the JPEG and build the flag from real tags."""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "checkpoint_photo.jpg"
BRIEF = ROOT / "public" / "photo_brief.txt"

TYPE_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8}


def find_exif_tiff(data: bytes) -> bytes:
    if not data.startswith(b"\xff\xd8"):
        raise ValueError("not a JPEG file")
    offset = 2
    while offset + 4 <= len(data):
        if data[offset] != 0xFF:
            raise ValueError("bad JPEG marker")
        marker = data[offset + 1]
        if marker in (0xD8, 0xD9):
            offset += 2
            continue
        if marker == 0xDA:
            break
        (length,) = struct.unpack(">H", data[offset + 2 : offset + 4])
        segment = data[offset + 4 : offset + 2 + length]
        if marker == 0xE1 and segment.startswith(b"Exif\x00\x00"):
            return segment[6:]
        offset += 2 + length
    raise ValueError("EXIF APP1 segment not found")


def parse_tiff(tiff: bytes) -> tuple[dict[int, object], dict[int, object]]:
    if tiff[:2] == b"II":
        endian = "<"
    elif tiff[:2] == b"MM":
        endian = ">"
    else:
        raise ValueError("invalid TIFF byte order")
    if struct.unpack(endian + "H", tiff[2:4])[0] != 42:
        raise ValueError("invalid TIFF magic")

    def read_ifd(offset: int) -> dict[int, object]:
        if offset <= 0 or offset + 2 > len(tiff):
            raise ValueError("TIFF IFD offset out of range")
        (count,) = struct.unpack(endian + "H", tiff[offset : offset + 2])
        tags: dict[int, object] = {}
        for index in range(count):
            entry = offset + 2 + index * 12
            if entry + 12 > len(tiff):
                raise ValueError("truncated TIFF entry")
            tag, typ, n = struct.unpack(endian + "HHI", tiff[entry : entry + 8])
            size = TYPE_SIZES.get(typ, 1) * n
            value_field = tiff[entry + 8 : entry + 12]
            if size <= 4:
                raw = value_field[:size]
            else:
                (value_offset,) = struct.unpack(endian + "I", value_field)
                raw = tiff[value_offset : value_offset + size]
            if typ == 2:
                tags[tag] = raw.split(b"\x00", 1)[0].decode("ascii", "replace")
            elif typ == 3 and n == 1:
                tags[tag] = struct.unpack(endian + "H", raw[:2])[0]
            elif typ == 4 and n == 1:
                tags[tag] = struct.unpack(endian + "I", raw[:4])[0]
            else:
                tags[tag] = raw
        return tags

    ifd0_offset = struct.unpack(endian + "I", tiff[4:8])[0]
    ifd0 = read_ifd(ifd0_offset)
    exif_ifd: dict[int, object] = {}
    if isinstance(ifd0.get(0x8769), int):
        exif_ifd = read_ifd(int(ifd0[0x8769]))
    return ifd0, exif_ifd


def extract_flag() -> str:
    brief = BRIEF.read_text(encoding="utf-8") if BRIEF.is_file() else ""
    if "camera model" not in brief or "software" not in brief:
        raise ValueError("photo brief is missing or incomplete")
    ifd0, exif_ifd = parse_tiff(find_exif_tiff(ARTIFACT.read_bytes()))
    model = str(ifd0.get(0x0110, "")).strip()
    software = str(ifd0.get(0x0131, "")).strip().replace(" ", "")
    date_raw = str(exif_ifd.get(0x9003, "")).strip()
    match = re.fullmatch(r"(\d{4}):(\d{2}):(\d{2})[ T]\d{2}:\d{2}:\d{2}", date_raw)
    if not model or not software or not match:
        raise ValueError("Model, Software, or DateTimeOriginal EXIF tag is missing")
    date_compact = "".join(match.groups())
    if not ifd0.get(0x010F):
        raise ValueError("Make tag is missing; EXIF block looks incomplete")
    return f"LKS{{{model}_{date_compact}_{software}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
