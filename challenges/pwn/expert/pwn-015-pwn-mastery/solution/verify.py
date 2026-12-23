"""Verify PWN-015: invert the multi-stage canary, PIE, and LCG transformation."""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "pwn_mastery"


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
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise ValueError("artefak bukan ELF")
    if data[4] != 2 or data[5] != 1:
        raise ValueError("artefak harus ELF64 little-endian")
    if struct.unpack_from("<H", data, 18)[0] != 62:
        raise ValueError("artefak harus x86-64")
    if data.count(magic) != 1:
        raise ValueError("blob unik tidak ditemukan")
    return data.index(magic)


def _check_blob(blob: bytes, body_len: int) -> None:
    if len(blob) != body_len + 4:
        raise ValueError("blob terpotong atau ukuran tidak sesuai")
    if _fnv1a(blob[:body_len]) != struct.unpack_from("<I", blob, body_len)[0]:
        raise ValueError("checksum blob tidak cocok")


def _decode(data: bytes) -> str:
    off = _locate(data, b"PWN015PM")
    blob = data[off:off + 44]
    _check_blob(blob, 40)
    length, seed = blob[8], blob[9]
    canary = blob[12:20]
    state = struct.unpack_from("<I", blob, 20)[0]
    if not 1 <= length <= 16 or canary[0] != 0 or state == 0:
        raise ValueError("parameter multi-stage tidak valid")
    out = bytearray()
    for index in range(length):
        state = (state * 1103515245 + 12345) & 0xFFFFFFFF
        value = (blob[24 + index] - ((seed + index * 7) & 0xFF)) & 0xFF
        value ^= canary[index % 8]
        value = _rotr8(value, ((state >> 16) % 3) + 1)
        value ^= (state >> 24) & 0xFF
        out.append(value)
    return bytes(out).decode("ascii")


def main() -> int:
    try:
        token = _decode(ARTIFACT.read_bytes())
        if not re.fullmatch(r"[a-z0-9_]+", token):
            raise ValueError("token hasil dekode tidak valid")
        print(f"LKS{{pwn_{token}}}")
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
