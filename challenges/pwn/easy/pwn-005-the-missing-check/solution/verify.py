"""Verify PWN-005: decode the token reached through the missing upper-bound check."""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "missing_check"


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
    off = _locate(data, b"PWN005MC")
    blob = data[off:off + 32]
    _check_blob(blob, 28)
    length, shift, key = blob[8], blob[9], blob[10]
    if not 1 <= length <= 16 or shift >= length:
        raise ValueError("parameter batas indeks tidak valid")
    return bytes(blob[12 + ((i + shift) % length)] ^ key for i in range(length)).decode("ascii")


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
