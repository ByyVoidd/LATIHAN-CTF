"""Verify CRY-008: factor the small RSA modulus and decrypt the integer clue."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "rsa_case.txt"


def _parse_field(raw: str, name: str) -> int:
    found = re.search(rf"^{name}\s*=\s*(\d+)\s*$", raw, re.MULTILINE)
    if not found:
        raise ValueError(f"{name} is missing")
    return int(found.group(1))


def extract_flag() -> str:
    raw = ARTIFACT.read_text(encoding="utf-8")
    n = _parse_field(raw, "n")
    e = _parse_field(raw, "e")
    c = _parse_field(raw, "c")
    if n <= 1 or e <= 1 or not 0 <= c < n:
        raise ValueError("invalid RSA parameters")

    factor = None
    if n % 2 == 0:
        factor = 2
    else:
        candidate = 3
        while candidate * candidate <= n:
            if n % candidate == 0:
                factor = candidate
                break
            candidate += 2
    if factor is None:
        raise ValueError("modulus did not factor with trial division")
    p, q = factor, n // factor
    phi = (p - 1) * (q - 1)
    try:
        d = pow(e, -1, phi)
    except ValueError as exc:
        raise ValueError("public exponent is not invertible modulo phi") from exc
    m = pow(c, d, n)
    if pow(m, e, n) != c:
        raise ValueError("decryption failed re-encryption check")
    if not 100000 <= m <= 999999:
        raise ValueError("decrypted integer is not a six-digit clue")
    return f"LKS{{rsa_clue_{m}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
