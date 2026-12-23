"""Seed the challenge catalog into the database."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import get_settings  # noqa: E402
from app.db.session import Database  # noqa: E402
from app.services.platform_config import load_platform_config  # noqa: E402
from app.services.seed_service import (  # noqa: E402
    CatalogValidationError,
    seed_catalog,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed challenge ke database LKS CTF Training Lab.")
    parser.add_argument(
        "--challenges-root",
        type=Path,
        default=None,
        help="Folder challenge (default: CHALLENGE_ROOT dari .env).",
    )
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="Izinkan katalog belum lengkap. Challenge yang hilang tidak dinonaktifkan.",
    )
    parser.add_argument(
        "--category",
        default=None,
        help="Seed hanya satu kategori (misalnya web). Distribusi dan penonaktifan dibatasi ke kategori itu.",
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
    database = Database(settings.sqlalchemy_database_url)

    try:
        with database.session() as db:
            report = seed_catalog(
                db,
                challenge_root,
                platform,
                settings.flag_pepper,
                allow_incomplete=args.allow_incomplete,
                categories=categories,
            )
    except CatalogValidationError as exc:
        print("Seed gagal:", file=sys.stderr)
        for error in exc.errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    finally:
        database.dispose()

    print(f"Root katalog    : {challenge_root}")
    print(f"Challenge aktif : {report.total_challenges}")
    print(f"Baru            : {len(report.created)}")
    print(f"Diperbarui      : {len(report.updated)}")
    print(f"Hint            : {report.total_hints}")
    print(f"File            : {report.total_files}")
    if report.deactivated:
        print(f"Dinonaktifkan   : {', '.join(report.deactivated)}")
    print("Seed selesai.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
