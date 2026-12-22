"""Derive the flag from the chunked HTTP response artifact."""

from __future__ import annotations

import base64
import re
import sys
from pathlib import Path

ARTIFACT = Path(__file__).resolve().parents[1] / "public" / "response.http"


def extract_flag() -> str:
    raw = ARTIFACT.read_text(encoding="utf-8")
    match = re.search(r"\r?\n\r?\n(.*)", raw, re.S)
    if not match:
        raise ValueError("Body respons tidak ditemukan.")
    lines = match.group(1).splitlines()
    chunks: list[str] = []
    index = 0
    while index < len(lines):
        size_line = lines[index].strip()
        if not size_line:
            index += 1
            continue
        size = int(size_line.split(";", 1)[0], 16)
        if size == 0:
            break
        data = lines[index + 1] if index + 1 < len(lines) else ""
        chunks.append(data[:size])
        index += 2
    body = "".join(chunks)
    clue_match = re.search(r"clue=([A-Za-z0-9+/=]+)", body)
    if not clue_match:
        raise ValueError("Nilai clue tidak ditemukan pada body.")
    return base64.b64decode(clue_match.group(1)).decode("utf-8")


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001 - verifier must report a clear failure
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
