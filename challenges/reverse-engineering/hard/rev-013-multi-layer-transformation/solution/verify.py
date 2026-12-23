"""Verify REV-013: invert the S-box, rotation, LCG stream, and byte reversal layers."""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "layer13_transform"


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
    off = _locate(data, b"REV013ML")
    blob = data[off:off + 52]
    _check_blob(blob, 48)
    length = blob[8]
    seed = struct.unpack_from("<I", blob, 12)[0]
    sbox = list(blob[16:32])
    target = blob[32:48]
    if not 1 <= length <= 16 or sorted(sbox) != list(range(16)):
        raise ValueError("parameter lapisan tidak valid")
    inverse = [0] * 16
    for index, value in enumerate(sbox):
        inverse[value] = index
    state = seed
    out = bytearray()
    for index in range(length):
        state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
        value = target[length - 1 - index] ^ ((state >> 24) & 0xFF)
        value = _rotr8(value, (index % 3) + 1)
        plain = (inverse[value >> 4] << 4) | inverse[value & 0x0F]
        out.append(plain)
    return bytes(out).decode("ascii")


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
