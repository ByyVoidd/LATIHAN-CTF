"""Verify CRY-012: factor a close-prime RSA modulus with Fermat's method."""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "modulus.txt"


def _parse_field(raw: str, name: str) -> int:
    found = re.search(rf"^{name}\s*=\s*(\d+)\s*$", raw, re.MULTILINE)
    if not found:
        raise ValueError(f"{name} is missing")
    return int(found.group(1))


def _fermat_factor(n: int, limit: int = 100000) -> tuple[int, int]:
    if n <= 1:
        raise ValueError("modulus must be greater than one")
    a = math.isqrt(n)
    if a * a < n:
        a += 1
    for _ in range(limit):
        b_squared = a * a - n
        b = math.isqrt(b_squared)
        if b * b == b_squared:
            p, q = a - b, a + b
            if p > 1 and q > 1 and p * q == n:
                return p, q
        a += 1
    raise ValueError("Fermat factorization exceeded its iteration budget")


def extract_flag() -> str:
    raw = ARTIFACT.read_text(encoding="utf-8")
    n = _parse_field(raw, "n")
    e = _parse_field(raw, "e")
    c = _parse_field(raw, "c")
    if e <= 1 or not 0 <= c < n:
        raise ValueError("invalid RSA parameters")
    p, q = _fermat_factor(n)
    phi = (p - 1) * (q - 1)
    try:
        d = pow(e, -1, phi)
    except ValueError as exc:
        raise ValueError("public exponent is not invertible modulo phi") from exc
    m = pow(c, d, n)
    if pow(m, e, n) != c:
        raise ValueError("decryption failed re-encryption check")
    length = max(1, (m.bit_length() + 7) // 8)
    try:
        token = m.to_bytes(length, "big").decode("ascii")
    except UnicodeDecodeError as exc:
        raise ValueError("decrypted token is not ASCII") from exc
    if not re.fullmatch(r"factor-key-\d{4}", token):
        raise ValueError("decrypted token has an unexpected format")
    return f"LKS{{fermat_{token.replace('-', '_')}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
