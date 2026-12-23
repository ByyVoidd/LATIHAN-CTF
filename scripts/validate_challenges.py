"""Validate challenge folders without touching the database."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import get_settings  # noqa: E402
from app.services.platform_config import load_platform_config  # noqa: E402
from app.services.seed_service import validate_catalog  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Validasi katalog challenge LKS CTF Training Lab.")
    parser.add_argument(
        "--challenges-root",
        type=Path,
        default=None,
        help="Folder challenge (default: CHALLENGE_ROOT dari .env).",
    )
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="Lewati pemeriksaan distribusi 5/5/3/2 per kategori.",
    )
    parser.add_argument(
        "--category",
        default=None,
        help="Validasi hanya satu kategori (distribusi diperiksa untuk kategori itu saja).",
    )
    args = parser.parse_args()

    settings = get_settings()
    platform = load_platform_config()
    categories = None
    if args.category:
        resolved_category = platform.resolve_category_key(args.category)
        if resolved_category not in platform.category_map:
            parser.error(f"Kategori tidak dikenal: {args.category}")
        categories = {resolved_category}
    challenge_root = (args.challenges_root or settings.resolved_challenge_root).resolve()

    result, errors = validate_catalog(
        challenge_root,
        platform,
        allow_incomplete=args.allow_incomplete,
        categories=categories,
    )

    print(f"Root katalog : {challenge_root}")
    print(f"Challenge    : {len(result.challenges)} valid")
    if errors:
        print(f"Error        : {len(errors)}")
        for error in errors:
            print(f"  - {error}")
        return 1

    counts = Counter((item.category, item.difficulty) for item in result.challenges)
    for category in platform.sorted_categories:
        parts = [
            f"{difficulty}={counts[(category.key, difficulty)]}"
            for difficulty in platform.difficulty_order
        ]
        print(f"  {category.key:<20} " + ", ".join(parts))
    if args.allow_incomplete:
        print("CATATAN: pemeriksaan distribusi dilewati (--allow-incomplete).")
    print("Katalog valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
