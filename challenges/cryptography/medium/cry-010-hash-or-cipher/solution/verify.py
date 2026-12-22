"""Verify CRY-010: identify the SHA-256 digest and match the candidate string."""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIGESTS = ROOT / "public" / "digests.txt"
CANDIDATES = ROOT / "public" / "candidates.txt"


def extract_flag() -> str:
    raw_digests = DIGESTS.read_text(encoding="utf-8")
    records = re.findall(r"^record_\d+:\s*([0-9a-f]+)\s*$", raw_digests, re.MULTILINE)
    if len(records) != 4:
        raise ValueError("expected four digest records")
    lengths = sorted(len(item) for item in records)
    if lengths != [32, 40, 64, 128]:
        raise ValueError("digest lengths do not identify the expected hash families")
    sha256_candidates = [item for item in records if len(item) == 64]
    if len(sha256_candidates) != 1:
        raise ValueError("expected exactly one 64-hex SHA-256 digest")
    target_digest = sha256_candidates[0]

    raw_candidates = CANDIDATES.read_text(encoding="utf-8").splitlines()
    candidates = [
        line.strip()
        for line in raw_candidates
        if re.fullmatch(r"[a-z0-9_]+", line.strip())
    ]
    if len(candidates) < 3:
        raise ValueError("candidate list is too short")
    matches = [
        item for item in candidates if hashlib.sha256(item.encode("utf-8")).hexdigest() == target_digest
    ]
    if len(matches) != 1:
        raise ValueError("expected exactly one candidate matching the SHA-256 digest")
    return f"LKS{{hash_sha256_{matches[0]}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
