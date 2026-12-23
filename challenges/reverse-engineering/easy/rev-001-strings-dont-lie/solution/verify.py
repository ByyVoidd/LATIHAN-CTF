"""Verify REV-001: recover the lookup code embedded in the beacon artifact."""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "beacon_strings"


def _fnv1a(data: bytes) -> int:
    value = 0x811C9DC5
    for byte in data:
        value ^= byte
        value = (value * 0x01000193) & 0xFFFFFFFF
    return value


def _rotl8(value: int, count: int) -> int:
    count &= 7
    return ((value << count) | (value >> ((8 - count) & 7))) & 0xFF


def _rotr8(value: int, count: int) -> int:
    count &= 7
    return ((value >> count) | (value << ((8 - count) & 7))) & 0xFF


def _locate(data: bytes, magic: bytes) -> int:
    if len(data) < 4 or data[:4] != b"\x7fELF":
        raise ValueError("artefak bukan ELF")
    if data.count(magic) != 1:
        raise ValueError("blob unik tidak ditemukan")
    return data.index(magic)


def _check_blob(blob: bytes, body_len: int) -> None:
    if len(blob) != body_len + 4:
        raise ValueError("blob terpotong atau ukuran tidak sesuai")
    if _fnv1a(blob[:body_len]) != struct.unpack_from("<I", blob, body_len)[0]:
        raise ValueError("checksum blob tidak cocok")


def _decode(data: bytes) -> str:
    if not data.startswith(b"\x7fELF"):
        raise ValueError("artefak bukan ELF")
    marker = b"lookup code = "
    if data.count(marker) != 1:
        raise ValueError("penanda lookup code tidak unik")
    start = data.index(marker) + len(marker)
    newline = data.find(b"\n", start)
    terminator = data.find(b"\x00", start)
    ends = [pos for pos in (newline, terminator) if pos > start]
    if not ends:
        raise ValueError("lookup code tidak ditutup")
    token = data[start:min(ends)].decode("ascii")
    if not token:
        raise ValueError("lookup code kosong")
    return token


def main() -> int:
    try:
        token = _decode(ARTIFACT.read_bytes())
        if not re.fullmatch(r"[a-z0-9_]+", token):
            raise ValueError("token hasil dekode tidak valid")
        print(f"LKS{{rev_{token}}}")
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
