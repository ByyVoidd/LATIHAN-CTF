"""Verify REV-009: reconstruct the unique accepting path through the finite state machine."""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "fsm_runner"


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
    off = _locate(data, b"REV009FS")
    blob = data[off:off + 144]
    _check_blob(blob, 140)
    edge_count = blob[9]
    if edge_count == 0 or edge_count > 32:
        raise ValueError("jumlah edge tidak valid")
    start_state = blob[10]
    accept_state = blob[11]
    outgoing: dict[int, list[tuple[int, int]]] = {}
    for index in range(edge_count):
        base = 12 + index * 4
        frm, to, ch, _ = blob[base:base + 4]
        outgoing.setdefault(frm, []).append((ch, to))

    paths: list[bytes] = []

    def walk(state: int, text: bytes, seen: frozenset[int]) -> None:
        if state == accept_state:
            paths.append(text)
            return
        if len(text) >= 32:
            return
        for ch, to in sorted(outgoing.get(state, [])):
            if to not in seen:
                walk(to, text + bytes([ch]), seen | {to})

    walk(start_state, b"", frozenset({start_state}))
    if len(paths) != 1:
        raise ValueError("jalur FSM penerima tidak unik")
    return paths[0].decode("ascii")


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
