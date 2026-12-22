"""Verify CRY-002: invert the bottom-up columnar route transposition."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "route_message.txt"


def extract_flag() -> str:
    raw = ARTIFACT.read_text(encoding="utf-8")
    grid = re.search(r"Grid: (\d+) rows x (\d+) columns", raw)
    if not grid:
        raise ValueError("grid dimensions are missing")
    rows, cols = int(grid.group(1)), int(grid.group(2))
    if "CIPHERTEXT:" not in raw:
        raise ValueError("route_message.txt is missing CIPHERTEXT")
    ciphertext = "".join(raw.split("CIPHERTEXT:", 1)[1].split())
    if len(ciphertext) != rows * cols or not ciphertext.isalpha() or not ciphertext.isupper():
        raise ValueError("ciphertext length or alphabet is invalid")

    matrix = [[""] * cols for _ in range(rows)]
    cursor = 0
    for col in range(cols):
        chunk = ciphertext[cursor : cursor + rows]
        cursor += rows
        for row in range(rows):
            matrix[row][col] = chunk[rows - 1 - row]
    plaintext = "".join("".join(row) for row in matrix)
    found = re.search(r"^HOLDTHE([A-Z]+)GATEUNTIL([A-Z]+)CODE", plaintext)
    if not found:
        raise ValueError("decoded route does not contain the expected instruction")
    return f"LKS{{route_{found.group(1).lower()}_{found.group(2).lower()}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
