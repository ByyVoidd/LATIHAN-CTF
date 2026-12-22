"""Verify CRY-014: brute-force the timestamp seed of a weak PRNG and predict the next token."""

from __future__ import annotations

import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "public" / "tokens.json"


def _timestamp(value: str) -> int:
    parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return int(parsed.timestamp())


def extract_flag() -> str:
    data = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    if "Mersenne Twister" not in data.get("generator", ""):
        raise ValueError("generator description is missing")
    observed_tokens = data["observed_tokens"]
    if not isinstance(observed_tokens, list) or len(observed_tokens) < 4:
        raise ValueError("too few observed tokens")
    if any(re.fullmatch(r"[0-9a-f]{8}", token) is None for token in observed_tokens):
        raise ValueError("observed token format is invalid")
    observed = [int(token, 16) for token in observed_tokens]
    window = data["seed_window_utc"]
    start, end = _timestamp(window["start"]), _timestamp(window["end"])
    if end < start or end - start > 200000:
        raise ValueError("seed window is invalid or too wide")

    matches: list[str] = []
    for seed in range(start, end + 1):
        rng = random.Random(seed)
        if all(rng.getrandbits(32) == expected for expected in observed):
            matches.append(f"{rng.getrandbits(32):08x}")
    if len(matches) != 1:
        raise ValueError("expected exactly one matching timestamp seed")
    return f"LKS{{weak_mt19937_{matches[0]}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
