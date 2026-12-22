"""Verify FOR-006: rebuild the split ZIP, read the ledger, and compute the merchant totals."""

from __future__ import annotations

import csv
import io
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
HANDOVER = PUBLIC / "handover.txt"


def extract_flag() -> str:
    if not HANDOVER.is_file() or "Reassemble" not in HANDOVER.read_text(encoding="utf-8"):
        raise ValueError("handover note is missing or incomplete")
    parts = []
    for index in range(1, 4):
        part = PUBLIC / f"backup.zip.{index:03d}"
        if not part.is_file() or part.stat().st_size == 0:
            raise ValueError(f"missing archive part {part.name}")
        parts.append(part.read_bytes())
    archive_bytes = b"".join(parts)
    if not archive_bytes.startswith(b"PK\x03\x04"):
        raise ValueError("reassembled bytes are not a ZIP archive; check part order")
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        bad = archive.testzip()
        if bad is not None:
            raise ValueError(f"corrupt archive entry: {bad}")
        names = set(archive.namelist())
        if not {"README.txt", "ledger.csv"} <= names:
            raise ValueError("archive is missing README.txt or ledger.csv")
        ledger = archive.read("ledger.csv").decode("utf-8")

    rows = list(csv.DictReader(io.StringIO(ledger)))
    if len(rows) != 12:
        raise ValueError(f"expected 12 ledger rows, found {len(rows)}")
    totals: dict[str, int] = defaultdict(int)
    settled_count = 0
    for row in rows:
        status = row["status"].strip().upper()
        if status == "REVERSED":
            continue
        if status != "SETTLED":
            raise ValueError(f"unexpected ledger status: {row['status']!r}")
        amount = int(row["amount"])
        totals[row["merchant"].strip()] += amount
        settled_count += 1
    if settled_count != 11 or len(totals) < 2:
        raise ValueError("unexpected settled row count or merchant count")
    top_merchant, top_total = max(totals.items(), key=lambda item: item[1])
    if sorted(totals.values(), reverse=True)[0] == sorted(totals.values(), reverse=True)[1]:
        raise ValueError("merchant winner is not unique")
    slug = top_merchant.strip().lower().replace(" ", "-")
    return f"LKS{{{slug}_{top_total}_{settled_count}}}"


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
