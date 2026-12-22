"""Extract and hex-decode the lab_note cookie."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ARTIFACT = Path(__file__).resolve().parents[1] / "public" / "set_cookie_capture.txt"


def extract_flag() -> str:
    raw = ARTIFACT.read_text(encoding="utf-8")
    match = re.search(r"^Set-Cookie:\s*lab_note=([0-9a-fA-F]+)", raw, re.M)
    if not match:
        raise ValueError("Cookie lab_note tidak ditemukan.")
    return bytes.fromhex(match.group(1)).decode("utf-8")


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
