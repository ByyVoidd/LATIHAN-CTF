"""Verify CRY-013: validate RSA PKCS#1 v1.5 SHA-256 signatures and select the valid record."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "bundle.json"


def extract_flag() -> str:
    bundle = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    public_key = bundle["public_key"]
    n = int(public_key["n"])
    e = int(public_key["e"])
    key_bytes = int(bundle["key_bytes"])
    prefix = bytes.fromhex(bundle["digest_info_prefix_hex"])
    records = bundle["records"]
    if n <= 1 or e <= 1 or key_bytes < len(prefix) + 35:
        raise ValueError("invalid signature parameters")
    if not isinstance(records, list) or len(records) < 2:
        raise ValueError("signature records are missing")

    valid_records = []
    for record in records:
        message = record["message"]
        signature_bytes = bytes.fromhex(record["signature"])
        if len(signature_bytes) != key_bytes:
            continue
        signature = int.from_bytes(signature_bytes, "big")
        if signature >= n:
            continue
        recovered = pow(signature, e, n).to_bytes(key_bytes, "big")
        digest = hashlib.sha256(message.encode("utf-8")).digest()
        tail = prefix + digest
        padding_length = key_bytes - len(tail) - 3
        if padding_length < 8:
            continue
        expected = b"\x00\x01" + b"\xff" * padding_length + b"\x00" + tail
        if hmac.compare_digest(recovered, expected):
            valid_records.append(record)
    if len(valid_records) != 1:
        raise ValueError("expected exactly one valid signature record")
    message = valid_records[0]["message"]
    found = re.search(r"release-code:\s*([a-z]+-\d{3})", message)
    if not found:
        raise ValueError("release code is missing from the valid message")
    return f"LKS{{signature_{found.group(1).replace('-', '_')}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
