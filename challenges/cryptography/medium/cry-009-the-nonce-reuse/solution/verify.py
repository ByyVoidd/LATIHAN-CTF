"""Verify CRY-009: recover the second stream-cipher message from nonce reuse."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "nonce_case.txt"


def _parse_hex(raw: str, name: str) -> bytes:
    found = re.search(rf"^{name}\s*=\s*([0-9a-fA-F]+)\s*$", raw, re.MULTILINE)
    if not found:
        raise ValueError(f"{name} is missing")
    return bytes.fromhex(found.group(1))


def extract_flag() -> str:
    raw = ARTIFACT.read_text(encoding="utf-8")
    if "same key and nonce" not in raw:
        raise ValueError("nonce reuse description is missing")
    c1 = _parse_hex(raw, "c1_hex")
    c2 = _parse_hex(raw, "c2_hex")
    if not c1 or len(c1) != len(c2):
        raise ValueError("ciphertexts must have equal non-zero length")
    marker = "known_plaintext_1 = "
    if marker not in raw:
        raise ValueError("known_plaintext_1 is missing")
    p1_text = raw.split(marker, 1)[1].splitlines()[0].strip()
    p1 = p1_text.encode("ascii")
    if len(p1) != len(c1):
        raise ValueError("known plaintext length does not match ciphertext")
    p2 = bytes(a ^ b ^ c for a, b, c in zip(c1, c2, p1))
    try:
        text = p2.decode("ascii")
    except UnicodeDecodeError as exc:
        raise ValueError("recovered plaintext is not ASCII") from exc
    if not text.startswith("OVERRIDE:"):
        raise ValueError("recovered message does not start with OVERRIDE:")
    found = re.search(r"token=([a-z0-9_]+) is ready\.$", text)
    if not found:
        raise ValueError("token is missing from recovered message")
    return f"LKS{{nonce_reuse_{found.group(1)}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
