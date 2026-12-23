"""Verify REV-014: emulate the broken register interpreter and recover its memory output."""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "interp14_broken"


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
    off = _locate(data, b"REV014IN")
    blob = data[off:off + 272]
    _check_blob(blob, 268)
    out_len = blob[8]
    code_len = blob[9]
    if not 1 <= out_len <= 32 or not 1 <= code_len <= 64:
        raise ValueError("header interpreter tidak valid")
    code = blob[12:268]
    regs = [0] * 8
    mem = bytearray(256)
    ip = 0
    zero = False
    halted = False
    steps = 0
    while ip < code_len and steps < 4096:
        base = ip * 4
        if base + 4 > len(code):
            raise ValueError("instruksi terpotong")
        op, a, b, _ = code[base:base + 4]
        ip += 1
        steps += 1
        if op == 0x01:
            regs[a & 7] = b & 0xFF
        elif op == 0x02:
            regs[a & 7] ^= regs[b & 7]
            regs[a & 7] &= 0xFF
        elif op == 0x03:
            regs[a & 7] = (regs[a & 7] + regs[b & 7]) & 0xFF
        elif op == 0x04:
            value = regs[a & 7]
            shift = b & 7
            if shift:
                value = ((value >> shift) | (value << (8 - shift))) & 0xFF
            regs[a & 7] = value
        elif op == 0x05:
            mem[b] = regs[a & 7] & 0xFF
        elif op == 0x06:
            regs[a & 7] = mem[b]
        elif op == 0x07:
            if regs[a & 7] != 0:
                ip = b
        elif op == 0x08:
            zero = regs[a & 7] == regs[b & 7]
        elif op == 0x09:
            if zero:
                ip = a
        elif op == 0x0A:
            ip = a
        elif op == 0x0B:
            halted = True
            break
        elif op == 0x0C:
            pass
        else:
            raise ValueError(f"opcode interpreter tidak dikenal: {op:#x}")
    if not halted:
        raise ValueError("interpreter tidak berhenti secara normal")
    return bytes(mem[:out_len]).decode("ascii")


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
