"""Verify FOR-008: recover a local ZIP entry that is absent from the central directory."""

from __future__ import annotations

import io
import struct
import sys
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "evidence_bundle.zip"
NOTES = ROOT / "public" / "notes.txt"
LOCAL_SIGNATURE = b"PK\x03\x04"


def recover_orphans(data: bytes, central_names: set[str]) -> dict[str, bytes]:
    orphans: dict[str, bytes] = {}
    position = 0
    while True:
        offset = data.find(LOCAL_SIGNATURE, position)
        if offset < 0:
            break
        position = offset + 4
        if offset + 30 > len(data):
            continue
        header = struct.unpack("<HHHHHIIIHH", data[offset + 4 : offset + 30])
        (
            _version,
            flags,
            method,
            _mtime,
            _mdate,
            expected_crc,
            compressed_size,
            _uncompressed,
            name_len,
            extra_len,
        ) = header
        name_start = offset + 30
        name_end = name_start + name_len
        data_start = name_end + extra_len
        if data_start > len(data):
            continue
        try:
            name = data[name_start:name_end].decode("utf-8")
        except UnicodeDecodeError:
            continue
        if name in central_names or name.endswith("/"):
            continue
        if flags & 0x08 or compressed_size == 0:
            # Data descriptor is not used by this challenge bundle.
            continue
        payload = data[data_start : data_start + compressed_size]
        if len(payload) != compressed_size:
            continue
        try:
            if method == 0:
                content = payload
            elif method == 8:
                content = zlib.decompress(payload, -15)
            else:
                continue
        except zlib.error:
            continue
        if zlib.crc32(content) & 0xFFFFFFFF != expected_crc:
            continue
        orphans[name] = content
    return orphans


def extract_flag() -> str:
    if not NOTES.is_file() or "local file header" not in NOTES.read_text(encoding="utf-8"):
        raise ValueError("notes are missing or incomplete")
    data = ARTIFACT.read_bytes()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        bad = archive.testzip()
        if bad is not None:
            raise ValueError(f"central directory entry is corrupt: {bad}")
        central_names = set(archive.namelist())
    if len(central_names) != 2:
        raise ValueError(f"expected 2 visible entries, found {len(central_names)}")
    orphans = recover_orphans(data, central_names)
    target = "deleted/audit_export.txt"
    if target not in orphans:
        raise ValueError("deleted/audit_export.txt was not recovered")
    text = orphans[target].decode("utf-8")
    values: dict[str, str] = {}
    for line in text.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    if values.get("ticket") != "IR-4410":
        raise ValueError("recovered entry does not belong to IR-4410")
    for key in ("operator", "token_a", "token_b"):
        if not values.get(key):
            raise ValueError(f"missing field {key}")
    return f"LKS{{{values['operator'].lower()}_{values['token_a'].lower()}_{values['token_b'].lower()}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
