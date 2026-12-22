"""Verify FOR-005: recompute SHA-256 for each manifest entry and find the mismatch."""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
MANIFEST = PUBLIC / "manifest.sha256"
NOTE = PUBLIC / "triage_note.txt"
LINE_PATTERN = re.compile(r"^([0-9a-f]{64})  ([A-Za-z0-9_./-]+)$")


def extract_flag() -> str:
    if not NOTE.is_file() or "manifest.sha256" not in NOTE.read_text(encoding="utf-8"):
        raise ValueError("triage note is missing or incomplete")
    entries: list[tuple[str, str]] = []
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        match = LINE_PATTERN.fullmatch(line.strip())
        if not match:
            raise ValueError(f"malformed manifest line: {line!r}")
        entries.append((match.group(1), match.group(2)))
    if len(entries) < 2:
        raise ValueError("manifest has too few entries")

    mismatches: list[tuple[str, str]] = []
    for expected, relative in entries:
        target = (PUBLIC / relative).resolve()
        try:
            target.relative_to(PUBLIC.resolve())
        except ValueError as exc:
            raise ValueError("manifest path escapes public directory") from exc
        if not target.is_file():
            raise ValueError(f"manifest target missing: {relative}")
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != expected:
            mismatches.append((relative, expected))
    if len(mismatches) != 1:
        raise ValueError(f"expected exactly one mismatching file, found {len(mismatches)}")
    relative, expected = mismatches[0]
    stem = Path(relative).stem
    return f"LKS{{{stem}_{expected[:8]}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
