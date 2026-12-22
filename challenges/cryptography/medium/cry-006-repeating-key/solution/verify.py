"""Verify CRY-006: recover a repeating XOR key from a known plaintext prefix."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "cipher.bin"
BRIEF = ROOT / "public" / "brief.txt"


def extract_flag() -> str:
    brief = BRIEF.read_text(encoding="utf-8")
    marker = "Known plaintext prefix at offset 0: "
    if marker not in brief:
        raise ValueError("known plaintext prefix is missing")
    prefix = brief.split(marker, 1)[1].splitlines()[0].strip().encode("ascii")
    ciphertext = ARTIFACT.read_bytes()
    if len(ciphertext) <= len(prefix):
        raise ValueError("ciphertext is too short")

    candidates: set[str] = set()
    for key_length in range(4, 11):
        if key_length > len(prefix):
            continue
        key = bytes(ciphertext[i] ^ prefix[i] for i in range(key_length))
        if not any(key):
            continue
        if any(ciphertext[i] ^ key[i % key_length] != prefix[i] for i in range(len(prefix))):
            continue
        plaintext = bytes(
            byte ^ key[index % key_length] for index, byte in enumerate(ciphertext)
        )
        if any(not 32 <= byte < 127 for byte in plaintext):
            continue
        text = plaintext.decode("ascii")
        found = re.search(r"^INCIDENT REPORT: .*recovery phrase=([a-z0-9-]+)\.$", text)
        if found:
            candidates.add(found.group(1))
    if len(candidates) != 1:
        raise ValueError("expected exactly one valid repeating-key XOR solution")
    token = next(iter(candidates))
    return f"LKS{{xor_repeat_{token.replace('-', '_')}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
