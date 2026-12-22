"""Reconstruct the flag from the leaked backup archive."""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

ARTIFACT = Path(__file__).resolve().parents[1] / "public" / "site_backup.zip"


def extract_flag() -> str:
    with zipfile.ZipFile(ARTIFACT) as archive:
        env_name = next(
            (name for name in archive.namelist() if name.endswith(".env.bak")),
            None,
        )
        if env_name is None:
            raise ValueError("File .env.bak tidak ditemukan di dalam arsip.")
        values: dict[str, str] = {}
        for line in archive.read(env_name).decode("utf-8").splitlines():
            if "=" in line and line.startswith("FLAG_PART_"):
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    required = ("FLAG_PART_A", "FLAG_PART_B", "FLAG_PART_C")
    missing = [key for key in required if key not in values]
    if missing:
        raise ValueError(f"Variabel flag tidak lengkap: {', '.join(missing)}")
    return "".join(values[key] for key in required)


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
