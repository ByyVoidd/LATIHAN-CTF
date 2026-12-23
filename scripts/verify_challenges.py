"""Main quality gate for a challenge category.

Usage:
  python scripts/verify_challenges.py                       # default: web
  python scripts/verify_challenges.py --with-labs           # web with Docker labs
  python scripts/verify_challenges.py --category forensics

Without --with-labs, lab verifiers run only when their loopback target is
already reachable. With --with-labs, the script starts missing labs through
scripts/lab_manager.py, runs every verifier, and stops only the labs it started.
Challenge categories without service labs simply skip lab startup.
The output never prints raw flags.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.security import verify_flag  # noqa: E402
from app.db.session import Database  # noqa: E402
from app.models import Challenge  # noqa: E402
from app.services.challenge_loader import (  # noqa: E402
    CatalogLoadResult,
    check_distribution,
    load_all_challenges,
)
from app.services.platform_config import PlatformConfig, load_platform_config  # noqa: E402
from app.services.seed_service import seed_catalog  # noqa: E402

DEFAULT_CATEGORY = "web"
EXPECTED_DISTRIBUTION = {"easy": 5, "medium": 5, "hard": 3, "expert": 2}
EXPECTED_TOTAL = sum(EXPECTED_DISTRIBUTION.values())
WRITEUP_HEADINGS = [
    "1. Challenge Overview",
    "2. Objective",
    "3. Initial Observation",
    "4. Hypothesis",
    "5. Analysis",
    "6. Tools Used",
    "7. Solution Explanation",
    "8. Verification",
    "9. Learning Points",
]
TEST_PEPPER = "verify-only-pepper-0123456789abcdef0123456789abcdef"


class Report:
    def __init__(self) -> None:
        self.failures = 0
        self.passes = 0

    def section(self, title: str) -> None:
        print(f"\n== {title} ==")

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        if ok:
            self.passes += 1
            print(f"[PASS] {name}" + (f" — {detail}" if detail else ""))
        else:
            self.failures += 1
            print(f"[FAIL] {name}" + (f" — {detail}" if detail else ""))
        return ok


def _target_reachable(target: str, timeout: float = 2.0) -> bool:
    try:
        with urllib.request.urlopen(target, timeout=timeout) as response:
            response.read(16)
            return True
    except urllib.error.HTTPError:
        return True
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return False


def _writeup_heading_errors(text: str) -> list[str]:
    errors: list[str] = []
    last_pos = -1
    for heading in WRITEUP_HEADINGS:
        pattern = re.compile(r"^#{1,6}\s+" + re.escape(heading) + r"\s*$", re.MULTILINE)
        match = pattern.search(text)
        if not match:
            errors.append(f"heading hilang: {heading}")
            continue
        if match.start() <= last_pos:
            errors.append(f"urutan heading salah: {heading}")
        last_pos = match.start()
    return errors


def _seed_check(
    root: Path,
    platform: PlatformConfig,
    loaded_flags: dict[str, str],
    category: str,
) -> tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="lks-verify-seed-") as temp_dir:
        db_path = (Path(temp_dir) / "verify.db").as_posix()
        database = Database(f"sqlite:///{db_path}")
        try:
            database.create_all()
            with database.session() as db:
                first = seed_catalog(
                    db,
                    root,
                    platform,
                    TEST_PEPPER,
                    categories={category},
                )
                rows = db.scalars(select(Challenge).where(Challenge.is_active.is_(True))).all()
                if len(rows) != len(loaded_flags):
                    return False, f"seed pertama menghasilkan {len(rows)} challenge aktif, seharusnya {len(loaded_flags)}"
                seen_ids = {row.id for row in rows}
                if seen_ids != set(loaded_flags):
                    return False, "ID challenge hasil seed tidak cocok dengan katalog."
                for row in rows:
                    if not verify_flag(loaded_flags[row.id], row.flag_hmac, TEST_PEPPER):
                        return False, f"HMAC flag tidak cocok untuk {row.id}"
                second = seed_catalog(
                    db,
                    root,
                    platform,
                    TEST_PEPPER,
                    categories={category},
                )
                all_rows = db.scalars(select(Challenge)).all()
                if all_rows and len(all_rows) != len(rows):
                    return False, "seed ulang membuat baris duplikat."
                if second.created:
                    return False, f"seed ulang membuat challenge baru: {', '.join(second.created)}"
                if len(second.updated) != len(loaded_flags):
                    return False, "seed ulang tidak memperbarui seluruh challenge."
                if first.created != sorted(loaded_flags):
                    return False, "seed pertama tidak membuat seluruh challenge."
            return True, f"{len(loaded_flags)} challenge dibuat, seed ulang idempoten, HMAC flag tervalidasi"
        finally:
            database.dispose()


def _run_verifier(verify_path: Path, expected_flag: str, timeout: int) -> tuple[bool, str]:
    try:
        source = verify_path.read_text(encoding="utf-8")
        compile(source, str(verify_path), "exec")
    except (OSError, SyntaxError) as exc:
        return False, f"verifier tidak dapat dikompilasi: {exc}"
    try:
        completed = subprocess.run(
            [sys.executable, str(verify_path)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False, f"verifier melewati batas waktu {timeout} detik."
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip().splitlines()
        return False, f"exit {completed.returncode}: " + (detail[-1][:160] if detail else "tanpa output")
    lines = [line.strip() for line in (completed.stdout or "").splitlines() if line.strip()]
    if not lines:
        return False, "verifier tidak mencetak output."
    if lines[-1] != expected_flag:
        return False, "baris terakhir output verifier tidak sama dengan flag challenge."
    return True, "verifier mencetak flag yang benar"


def _start_labs(ids: list[str], timeout: int) -> tuple[bool, str]:
    manager = ROOT / "scripts" / "lab_manager.py"
    try:
        completed = subprocess.run(
            [sys.executable, str(manager), "start", ",".join(ids), "--timeout", str(timeout)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=max(timeout * len(ids) + 180, 300),
        )
    except subprocess.TimeoutExpired:
        return False, "lab_manager start melewati batas waktu."
    output = "\n".join(line for line in (completed.stdout + completed.stderr).splitlines() if line.strip())
    if completed.returncode != 0:
        tail = output.splitlines()[-8:]
        return False, "; ".join(tail)[:400]
    return True, output


def _stop_labs(ids: list[str]) -> None:
    manager = ROOT / "scripts" / "lab_manager.py"
    try:
        subprocess.run(
            [sys.executable, str(manager), "stop", ",".join(ids)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=300,
        )
    except subprocess.TimeoutExpired:
        print(f"[WARN] lab_manager stop melewati batas waktu untuk: {', '.join(ids)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifikasi lengkap challenge per kategori.")
    parser.add_argument(
        "--category",
        default=DEFAULT_CATEGORY,
        help=f"Kategori challenge yang diverifikasi (default: {DEFAULT_CATEGORY}).",
    )
    parser.add_argument("--with-labs", action="store_true", help="Jalankan lab Docker yang belum aktif lalu verifikasi.")
    parser.add_argument("--challenges-root", type=Path, default=None, help="Folder challenge (default: CHALLENGE_ROOT).")
    parser.add_argument("--verifier-timeout", type=int, default=90, help="Batas waktu per verifier (detik).")
    parser.add_argument("--lab-timeout", type=int, default=90, help="Batas waktu tunggu lab siap (detik).")
    args = parser.parse_args()

    settings = get_settings()
    platform = load_platform_config()
    resolved_category = platform.resolve_category_key(args.category)
    if resolved_category not in platform.category_map:
        parser.error(f"Kategori tidak dikenal: {args.category}")
    category = resolved_category
    category_label = platform.category_map[category].label
    challenge_root = (args.challenges_root or settings.resolved_challenge_root).resolve()
    report = Report()

    print(f"LKS CTF Training Lab 2027 — Verifikasi {category_label}")
    print(f"Root katalog : {challenge_root}")
    print(f"Mode         : {'dengan lab Docker (--with-labs)' if args.with_labs else 'non-lab + lab yang sudah aktif'}")

    result: CatalogLoadResult = load_all_challenges(challenge_root, platform)
    category_challenges = [item for item in result.challenges if item.category == category]
    duplicate_flag_ids = set(result.duplicate_flags)
    true_duplicate_flags = [item.id for item in category_challenges if item.id in duplicate_flag_ids]

    report.section("KATALOG DAN METADATA")
    report.check(
        "Catalog loader compatibility",
        not result.errors and not result.duplicate_ids and not result.duplicate_slugs and not true_duplicate_flags,
        f"{len(category_challenges)} challenge {category} dimuat; error={len(result.errors)}"
        + (f"; detail: {result.errors[0][0]}: {result.errors[0][1]}" if result.errors else ""),
    )

    report.check(
        "Challenge count",
        len(category_challenges) == EXPECTED_TOTAL,
        f"ditemukan {len(category_challenges)}, seharusnya {EXPECTED_TOTAL}",
    )

    ids = [item.id for item in category_challenges]
    report.check("Unique challenge IDs", len(ids) == len(set(ids)), f"{len(set(ids))} ID unik")
    flags = [item.flag for item in category_challenges]
    report.check("Unique flags", len(flags) == len(set(flags)), f"{len(set(flags))} flag unik")

    counts = {difficulty: sum(1 for item in category_challenges if item.difficulty == difficulty) for difficulty in EXPECTED_DISTRIBUTION}
    report.check(
        "Difficulty distribution",
        counts == EXPECTED_DISTRIBUTION and not check_distribution(category_challenges, platform, categories={category}),
        ", ".join(f"{key}={value}" for key, value in counts.items()),
    )

    metadata_errors: list[str] = []
    for item in category_challenges:
        missing: list[str] = []
        for field_name in ("name", "slug", "description", "scenario", "author"):
            if not str(getattr(item, field_name, "")).strip():
                missing.append(field_name)
        for list_name in ("objectives", "topics", "tools", "learning_objectives"):
            if not getattr(item, list_name):
                missing.append(list_name)
        if not item.hints:
            missing.append("hints")
        if not str(item.points):
            missing.append("points")
        if not item.flag.startswith("LKS{") or not item.flag.endswith("}"):
            missing.append("flag_format")
        if missing:
            metadata_errors.append(f"{item.id}: {', '.join(missing)}")
    report.check(
        "Challenge metadata completeness",
        not metadata_errors,
        "semua field wajib, hint, dan poin terisi" if not metadata_errors else "; ".join(metadata_errors)[:300],
    )

    report.section("ARTEFAK, WRITEUP, DAN VERIFIER")
    artifact_errors: list[str] = []
    writeup_errors: list[str] = []
    verifier_errors: list[str] = []
    artifact_counts: dict[str, int] = {}
    for item in category_challenges:
        artifact_counts[item.id] = len(item.files)
        for file_in in item.files:
            if not file_in.absolute_path.is_file():
                artifact_errors.append(f"{item.id}: {file_in.storage_path} hilang")
        if item.lab is None and not item.files:
            artifact_errors.append(f"{item.id}: non-lab tanpa artefak publik")
        if item.lab is not None:
            compose = item.lab.get("compose")
            if not compose or not (item.source_dir / str(compose)).is_file():
                artifact_errors.append(f"{item.id}: compose lab tidak ditemukan")
        heading_issues = _writeup_heading_errors(item.writeup_md)
        if heading_issues:
            writeup_errors.append(f"{item.id}: {', '.join(heading_issues)}")
        verify_path = item.source_dir / "solution" / "verify.py"
        if not verify_path.is_file() or verify_path.stat().st_size == 0:
            verifier_errors.append(f"{item.id}: solution/verify.py tidak ada atau kosong")

    report.check(
        "Artifact availability",
        not artifact_errors,
        "semua artefak publik dan compose lab tersedia" if not artifact_errors else "; ".join(artifact_errors)[:300],
    )
    report.check(
        "Writeup availability and 9-section structure",
        not writeup_errors,
        "semua writeup memuat 9 heading berurutan" if not writeup_errors else "; ".join(writeup_errors)[:300],
    )
    report.check(
        "Verifier availability",
        not verifier_errors,
        "semua challenge memiliki solution/verify.py" if not verifier_errors else "; ".join(verifier_errors)[:300],
    )

    report.section("SEEDING DATABASE SEMENTARA")
    if category_challenges:
        seed_ok, seed_detail = _seed_check(
            challenge_root,
            platform,
            {item.id: item.flag for item in category_challenges},
            category,
        )
        report.check(
            f"Database seeding compatibility (partial {category}, idempotent)",
            seed_ok,
            seed_detail,
        )
    else:
        report.check(
            f"Database seeding compatibility (partial {category}, idempotent)",
            False,
            f"tidak ada challenge {category} untuk di-seed.",
        )

    report.section("VERIFIER PER CHALLENGE")
    lab_targets = {
        item.id: str(item.lab.get("target", "")).rstrip("/")
        for item in category_challenges
        if isinstance(item.lab, dict) and item.lab.get("type") == "service"
    }
    initially_up = {cid for cid, target in lab_targets.items() if target and _target_reachable(target)}
    labs_to_start: list[str] = []
    if args.with_labs:
        labs_to_start = [cid for cid in sorted(lab_targets) if cid not in initially_up]
        if labs_to_start:
            print(f"Menjalankan lab: {', '.join(labs_to_start)}")
            start_ok, start_detail = _start_labs(labs_to_start, args.lab_timeout)
            if not start_ok:
                print(f"[WARN] Sebagian atau semua lab gagal dijalankan: {start_detail}")
            else:
                print(f"Lab dijalankan: {', '.join(labs_to_start)}")
        else:
            print("Semua lab target sudah aktif; tidak ada lab yang perlu dijalankan.")

    challenge_results: list[tuple[str, str, str]] = []
    passed = 0
    failed = 0
    skipped = 0
    labs_reachable_now = 0

    try:
        for item in category_challenges:
            verify_path = item.source_dir / "solution" / "verify.py"
            is_lab = isinstance(item.lab, dict) and item.lab.get("type") == "service"
            if is_lab:
                target = lab_targets.get(item.id, "")
                reachable = bool(target) and _target_reachable(target)
                if not reachable:
                    if args.with_labs:
                        failed += 1
                        status = "FAIL"
                        detail = f"lab target tidak tersedia setelah start: {target}"
                    else:
                        skipped += 1
                        status = "SKIP"
                        detail = f"lab target belum aktif ({target}); jalankan dengan --with-labs untuk menguji"
                    challenge_results.append((item.id, status, detail))
                    print(f"[{status}] {item.id} {item.name} — {detail}")
                    continue
            ok, detail = _run_verifier(verify_path, item.flag, args.verifier_timeout)
            if ok:
                passed += 1
                status = "PASS"
            else:
                failed += 1
                status = "FAIL"
            artifact_note = f"artefak={artifact_counts[item.id]}" if not is_lab else "lab=service"
            challenge_results.append((item.id, status, detail))
            print(f"[{status}] {item.id} {item.name} ({item.difficulty}, {item.points} poin, {artifact_note}) — {detail}")
        labs_reachable_now = sum(
            1 for target in lab_targets.values() if target and _target_reachable(target)
        )
    finally:
        if labs_to_start:
            print(f"Menghentikan lab yang dijalankan oleh verifier: {', '.join(labs_to_start)}")
            _stop_labs(labs_to_start)

    report.section("RINGKASAN")
    print(f"Pemeriksaan statis : {report.passes} PASS, {report.failures} FAIL")
    print(f"Challenge diuji    : {passed} PASS, {failed} FAIL, {skipped} SKIP (belum diuji)")
    lab_ok = (not args.with_labs) or labs_reachable_now == len(lab_targets)
    report.check(
        "Docker lab availability",
        lab_ok,
        f"{len(initially_up)} sudah aktif; {len(labs_to_start)} dijalankan oleh verifier; "
        f"{labs_reachable_now}/{len(lab_targets)} target dapat dijangkau",
    )

    overall_fail = report.failures > 0 or failed > 0
    if overall_fail:
        print("HASIL AKHIR: FAIL")
        return 1
    if skipped:
        print(f"HASIL AKHIR: PASS (dengan {skipped} challenge lab belum diuji; jalankan --with-labs untuk verifikasi penuh)")
    else:
        print("HASIL AKHIR: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
