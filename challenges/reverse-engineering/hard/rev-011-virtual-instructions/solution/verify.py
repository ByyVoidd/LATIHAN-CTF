"""Verify REV-011: emulate the custom stack VM to recover the expected output."""

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "vm11_runner"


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
    off = _locate(data, b"REV011VM")
    blob = data[off:off + 144]
    _check_blob(blob, 140)
    out_len = blob[8]
    code_len = struct.unpack_from("<H", blob, 10)[0]
    if not 1 <= out_len <= 32 or not 1 <= code_len <= 128:
        raise ValueError("header VM tidak valid")
    code = blob[12:12 + code_len]
    mem = bytearray(256)
    stack: list[int] = []
    ip = 0
    halted = False
    steps = 0
    while ip < len(code) and steps < 10000:
        op = code[ip]
        ip += 1
        steps += 1
        if op == 0x01:
            if ip >= len(code) or len(stack) >= 64:
                raise ValueError("VM push di luar batas")
            stack.append(code[ip])
            ip += 1
        elif op == 0x02:
            if not stack or len(stack) >= 64:
                raise ValueError("VM dup tidak valid")
            stack.append(stack[-1])
        elif op in (0x03, 0x04):
            if len(stack) < 2:
                raise ValueError("VM aritmetika kekurangan operand")
            b = stack.pop()
            a = stack.pop()
            stack.append((a ^ b) & 0xFF if op == 0x03 else (a + b) & 0xFF)
        elif op == 0x05:
            if not stack:
                raise ValueError("VM rotate kekurangan operand")
            top = stack[-1] & 0xFF
            stack[-1] = ((top << 1) | (top >> 7)) & 0xFF
        elif op == 0x06:
            if ip >= len(code) or not stack:
                raise ValueError("VM store tidak valid")
            mem[code[ip]] = stack.pop() & 0xFF
            ip += 1
        elif op == 0x07:
            if ip >= len(code) or len(stack) >= 64:
                raise ValueError("VM load tidak valid")
            stack.append(mem[code[ip]])
            ip += 1
        elif op == 0x08:
            if len(stack) < 2:
                raise ValueError("VM swap kekurangan operand")
            stack[-1], stack[-2] = stack[-2], stack[-1]
        elif op == 0x09:
            halted = True
            break
        else:
            raise ValueError(f"opcode VM tidak dikenal: {op:#x}")
    if not halted:
        raise ValueError("VM tidak berhenti secara normal")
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
