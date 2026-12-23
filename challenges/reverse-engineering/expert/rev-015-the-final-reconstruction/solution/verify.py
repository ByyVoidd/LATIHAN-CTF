"""Verify REV-015: reconstruct the final token by inverting the stateful selected-S-box rounds."""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "final15_reconstruct"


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
    off = _locate(data, b"REV015FN")
    blob = data[off:off + 116]
    _check_blob(blob, 112)
    length, seed, sbox_raw, target = struct.unpack_from("<II64s32s", blob, 8)
    if not 1 <= length <= 32:
        raise ValueError("panjang token tidak valid")
    sboxes = [list(sbox_raw[i * 16:(i + 1) * 16]) for i in range(4)]
    if any(sorted(box) != list(range(16)) for box in sboxes):
        raise ValueError("S-box tidak valid")
    inverses = []
    for box in sboxes:
        inverse = [0] * 16
        for index, value in enumerate(box):
            inverse[value] = index
        inverses.append(inverse)
    state = seed
    out = bytearray()
    for index in range(length):
        state = (state * 1103515245 + 12345) & 0xFFFFFFFF
        selector = (state >> 24) & 3
        rotation = ((state >> 16) & 3) + 1
        value = (target[index] - (state & 0xFF)) & 0xFF
        value ^= (state >> 8) & 0xFF
        value = _rotr8(value, rotation)
        inverse = inverses[selector]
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
