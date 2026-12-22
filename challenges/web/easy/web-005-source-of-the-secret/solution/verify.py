"""Load the leaked maintenance module and call its public flag builder."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ARTIFACT = Path(__file__).resolve().parents[1] / "public" / "app.py"


def extract_flag() -> str:
    spec = importlib.util.spec_from_file_location("web_005_artifact", ARTIFACT)
    if spec is None or spec.loader is None:
        raise ValueError("Modul artefak tidak dapat dimuat.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return str(module.build_flag())


def main() -> int:
    try:
        print(extract_flag())
    except Exception as exc:  # noqa: BLE001
        print(f"Verifier gagal: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
