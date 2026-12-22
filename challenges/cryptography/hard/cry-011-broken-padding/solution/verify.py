"""Verify CRY-011: recover the CBC intermediate block from a padding transcript."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "transcript.json"
CASE = ROOT / "public" / "case.txt"
BLOCK_SIZE = 16


def _xor(left: bytes, right: bytes) -> bytes:
    return bytes(a ^ b for a, b in zip(left, right))


def extract_flag() -> str:
    case_text = CASE.read_text(encoding="utf-8")
    if "PKCS#7" not in case_text:
        raise ValueError("case note is missing PKCS#7 description")
    data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    if int(data.get("block_size", 0)) != BLOCK_SIZE:
        raise ValueError("unexpected block size")
    if data.get("padding_scheme") != "PKCS#7":
        raise ValueError("unexpected padding scheme")
    ciphertext = data["ciphertext"]
    c1 = bytes.fromhex(ciphertext["c1"])
    c2 = bytes.fromhex(ciphertext["c2"])
    if len(c1) != BLOCK_SIZE or len(c2) != BLOCK_SIZE:
        raise ValueError("ciphertext blocks must be 16 bytes")
    queries = data["queries"]
    if not isinstance(queries, list) or len(queries) < BLOCK_SIZE:
        raise ValueError("transcript queries are missing")

    target_hex = c2.hex()
    intermediate = [None] * BLOCK_SIZE
    for padding_target in range(1, BLOCK_SIZE + 1):
        idx = BLOCK_SIZE - padding_target
        valid_rows = [
            row
            for row in queries
            if row.get("padding_target") == padding_target
            and row.get("block") == target_hex
            and row.get("valid") is True
        ]
        if len(valid_rows) != 1:
            raise ValueError(f"padding_target {padding_target} does not have one valid row")
        prev = bytes.fromhex(valid_rows[0]["prev"])
        if len(prev) != BLOCK_SIZE:
            raise ValueError("chosen prev block is not 16 bytes")
        intermediate[idx] = prev[idx] ^ padding_target
    if any(value is None for value in intermediate):
        raise ValueError("intermediate block is incomplete")
    intermediate_bytes = bytes(intermediate)  # type: ignore[arg-type]
    padded = _xor(intermediate_bytes, c1)
    pad = padded[-1]
    if not 1 <= pad <= BLOCK_SIZE:
        raise ValueError("recovered plaintext has an invalid PKCS#7 pad byte")
    if padded[-pad:] != bytes([pad]) * pad:
        raise ValueError("recovered plaintext has inconsistent PKCS#7 padding")
    plaintext = padded[:-pad].decode("ascii")
    found = re.fullmatch(r"token=([a-z0-9_]+)", plaintext)
    if not found:
        raise ValueError("token is missing from unpadded plaintext")
    return f"LKS{{padding_{found.group(1)}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
