"""Verify CRY-004: recover the single-byte XOR key from a known ASCII crib."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "burst.bin"
NOTE = ROOT / "public" / "capture_note.txt"
CRIB = b"LOG:"


def extract_flag() -> str:
    note = NOTE.read_text(encoding="utf-8")
    if "single-byte XOR" not in note or "LOG:" not in note:
        raise ValueError("capture note is missing required clues")
    ciphertext = ARTIFACT.read_bytes()
    if len(ciphertext) < len(CRIB) + 10:
        raise ValueError("burst is too short")
    key = ciphertext[0] ^ CRIB[0]
    for index, expected in enumerate(CRIB):
        if ciphertext[index] ^ key != expected:
            raise ValueError("single-byte key does not reproduce the LOG: crib")
    plaintext = bytes(byte ^ key for byte in ciphertext)
    if any(not 32 <= byte < 127 for byte in plaintext):
        raise ValueError("decrypted burst is not printable ASCII")
    text = plaintext.decode("ascii")
    found = re.search(r"^LOG: .*tag=([a-z0-9_]+)\.$", text)
    if not found:
        raise ValueError("tag is missing from the decrypted burst")
    return f"LKS{{xor_{found.group(1)}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
