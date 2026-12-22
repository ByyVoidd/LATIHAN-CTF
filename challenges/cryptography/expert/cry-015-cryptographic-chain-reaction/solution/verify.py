"""Verify CRY-015: recover the RSA seed, derive the XOR keystream, and check the commitment."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "case_bundle.json"
BRIEF = ROOT / "public" / "brief.txt"


def _factor_small(n: int) -> tuple[int, int]:
    if n <= 1:
        raise ValueError("modulus must be greater than one")
    if n % 2 == 0:
        return 2, n // 2
    candidate = 3
    while candidate * candidate <= n:
        if n % candidate == 0:
            return candidate, n // candidate
        candidate += 2
    raise ValueError("modulus is prime or has no factor within the search")


def extract_flag() -> str:
    brief = BRIEF.read_text(encoding="utf-8")
    if "TOKEN=" not in brief or "commitment" not in brief:
        raise ValueError("brief is missing chain instructions")
    bundle = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    rsa = bundle["stage1_rsa"]
    n, e, c = int(rsa["n"]), int(rsa["e"]), int(rsa["c"])
    if n <= 1 or e <= 1 or not 0 <= c < n:
        raise ValueError("invalid RSA parameters")
    p, q = _factor_small(n)
    phi = (p - 1) * (q - 1)
    try:
        d = pow(e, -1, phi)
    except ValueError as exc:
        raise ValueError("public exponent is not invertible modulo phi") from exc
    seed_int = pow(c, d, n)
    if pow(seed_int, e, n) != c or seed_int >= 1 << 64:
        raise ValueError("decrypted seed does not fit the declared 8-byte encoding")
    seed = seed_int.to_bytes(8, "big")
    if any(not 32 <= byte < 127 for byte in seed):
        raise ValueError("decrypted seed is not printable ASCII")

    ciphertext = bytes.fromhex(bundle["stage2_stream"]["ciphertext_hex"])
    if len(ciphertext) < 16:
        raise ValueError("stream ciphertext is too short")
    keystream = bytearray()
    counter = 0
    while len(keystream) < len(ciphertext):
        keystream.extend(hashlib.sha256(seed + counter.to_bytes(4, "big")).digest())
        counter += 1
    plaintext_bytes = bytes(a ^ b for a, b in zip(ciphertext, keystream))
    try:
        plaintext = plaintext_bytes.decode("ascii")
    except UnicodeDecodeError as exc:
        raise ValueError("decrypted stream plaintext is not ASCII") from exc
    found = re.search(r"TOKEN=([a-z0-9-]+);", plaintext)
    if not found:
        raise ValueError("TOKEN marker is missing from stream plaintext")
    token = found.group(1)
    commitment = hashlib.sha256(seed + b"|" + token.encode("ascii")).hexdigest()
    expected_digest = str(bundle["stage3_commitment"]["digest"]).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", expected_digest):
        raise ValueError("commitment digest format is invalid")
    if not hmac.compare_digest(commitment, expected_digest):
        raise ValueError("commitment digest does not match the recovered seed and token")
    return f"LKS{{chain_{token.replace('-', '_')}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
