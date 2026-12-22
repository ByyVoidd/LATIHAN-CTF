"""Fixture verifier: derive the flag from the public artifact, not from a literal."""

from __future__ import annotations

import base64
import sys
from pathlib import Path

ARTIFACT = Path(__file__).resolve().parents[1] / "public" / "artifact.txt"


def main() -> int:
    clue = None
    for line in ARTIFACT.read_text(encoding="utf-8").splitlines():
        if line.lower().startswith("x-lab-clue:"):
            clue = line.split(":", 1)[1].strip()
            break
    if not clue:
        print("X-Lab-Clue tidak ditemukan.", file=sys.stderr)
        return 1
    print(base64.b64decode(clue).decode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
