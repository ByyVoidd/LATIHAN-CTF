"""Verify CRY-001: recover the plaintext from a Caesar-shifted intercept."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "intercept.txt"


def _decrypt(ciphertext: str, shift: int) -> str:
    chars = []
    for ch in ciphertext:
        if "A" <= ch <= "Z":
            chars.append(chr((ord(ch) - 65 - shift) % 26 + 65))
        else:
            chars.append(ch)
    return "".join(chars)


def extract_flag() -> str:
    raw = ARTIFACT.read_text(encoding="utf-8")
    if "CIPHERTEXT:" not in raw:
        raise ValueError("intercept.txt is missing CIPHERTEXT")
    ciphertext = raw.split("CIPHERTEXT:", 1)[1].strip()
    if len(ciphertext) < 20:
        raise ValueError("ciphertext is too short")

    matches = []
    for shift in range(1, 26):
        plaintext = _decrypt(ciphertext, shift)
        found = re.search(
            r"MEETING CODE: ([A-Z]+)\. RENDEZVOUS GRID: (\d+)\.", plaintext
        )
        if found:
            matches.append((shift, found.group(1), found.group(2)))
    if len(matches) != 1:
        raise ValueError("expected exactly one valid Caesar shift")
    _, code, grid = matches[0]
    return f"LKS{{caesar_{code.lower()}_{grid}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
