"""Build the flag from the X-Diag response headers."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ARTIFACT = Path(__file__).resolve().parents[1] / "public" / "proxy_headers.txt"


def parse_headers(raw: str) -> dict[str, str]:
    head = re.split(r"\r?\n\r?\n", raw, maxsplit=1)[0]
    headers: dict[str, str] = {}
    for line in head.splitlines()[1:]:
        if ":" not in line:
            continue
        name, value = line.split(":", 1)
        headers[name.strip().lower()] = value.strip()
    return headers


def extract_flag() -> str:
    headers = parse_headers(ARTIFACT.read_text(encoding="utf-8"))
    method = headers["x-diag-method"]
    service = headers["x-diag-service"]
    region = headers["x-diag-region"]
    return f"LKS{{{method}_{service}_{region}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
