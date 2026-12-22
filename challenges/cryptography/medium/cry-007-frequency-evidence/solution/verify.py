"""Verify CRY-007: invert the monoalphabetic substitution and read the vault phrase."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "cipher.txt"
NOTE = ROOT / "public" / "notes.txt"
PLAIN_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CIPHER_ALPHABET = "QWERTYUIOPASDFGHJKLZXCVBNM"


def extract_flag() -> str:
    note = NOTE.read_text(encoding="utf-8")
    if "monoalphabetic substitution" not in note:
        raise ValueError("substitution note is missing")
    ciphertext = ARTIFACT.read_text(encoding="utf-8").strip()
    if len(ciphertext) < 300:
        raise ValueError("ciphertext is too short for frequency analysis")
    table = str.maketrans(CIPHER_ALPHABET, PLAIN_ALPHABET)
    plaintext = ciphertext.translate(table)
    found = re.search(r"VAULT PHRASE IS ([A-Z]+-[A-Z]+-\d{3})\.", plaintext)
    if not found:
        raise ValueError("vault phrase is missing after substitution recovery")
    token = found.group(1)
    return f"LKS{{freq_{token.lower().replace('-', '_')}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
