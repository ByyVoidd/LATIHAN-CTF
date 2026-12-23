from __future__ import annotations

import hashlib
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.config import Settings
from app.core.security import verify_flag
from app.db.session import Database
from app.factory import create_app
from app.models import Challenge, ChallengeFile, Hint, Solve, User
from app.services.challenge_loader import (
    CatalogLoadResult,
    check_distribution,
    load_all_challenges,
)
from app.services.platform_config import PlatformConfig, load_platform_config
from app.services.seed_service import seed_catalog
from tests.conftest import DEFAULT_PASSWORD

ROOT = Path(__file__).resolve().parents[2]
CHALLENGES_ROOT = ROOT / "challenges"
CATEGORY = "reverse-engineering"
CHALLENGE_FOLDER = CHALLENGES_ROOT / CATEGORY
TEST_PEPPER = "phase3d-test-pepper-0123456789abcdef0123456789abcdef"

WRITEUP_HEADINGS = (
    "1. Challenge Overview",
    "2. Objective",
    "3. Initial Observation",
    "4. Hypothesis",
    "5. Analysis",
    "6. Tools Used",
    "7. Solution Explanation",
    "8. Verification",
    "9. Learning Points",
)

# SHA-256 artefak publik Phase 3D. Tes ini mendeteksi perubahan atau
# kehilangan artefak yang tidak disengaja, termasuk catatan dynamic probe.
EXPECTED_ARTIFACTS = {
    "easy/rev-001-strings-dont-lie/public/beacon_strings": "eefc2813c7c8bf4bc60fe36bc25a102a4d49161577bbc9891ab25c4de8a0e37d",
    "easy/rev-002-the-hidden-comparison/public/compare_gate": "fc4441c364de1f41781519590283fbf5334677a755e5caba5abb8944c852d73f",
    "easy/rev-003-follow-the-branch/public/branch_path": "02ed3edb1eb35f9aac66d020cfca1f5de688a6e8af3abc7a74957b14fdd7a249",
    "easy/rev-004-byte-by-byte/public/byte_transform": "b6ef43313040afab249ef9f070a1a56980b27603aa4fe16b1eff68fcd2b90e53",
    "easy/rev-005-the-unexpected-function/public/unexpected_module": "96b13c6ff7a61be6f6c93cafe535b39dd1af58cd9dbd10c2b22778a8d18b4507",
    "medium/rev-006-the-encoded-routine/public/routine_engine": "cff5b0cf3d47a23bceafd0d98c93437b41d704fecc05c9ed9e8b488d379abde1",
    "medium/rev-007-stack-of-clues/public/stack_assembler": "caa5353361db95546ca76be9cffa066ceb851ea4357e6ed860296baa325bf6db",
    "medium/rev-008-the-compilers-fingerprint/public/compiler_print": "828e97cdb2de2997df6bcb81e7056e4d7edb30e9baa1914e7ce4b9180cacd3a0",
    "medium/rev-009-state-machine/public/fsm_runner": "ba915cd98d8512bc082a7d3cb57b92db6c17864f21028aed4d6686c5b66ed1a3",
    "medium/rev-010-dynamic-clues/public/dyn_probe": "cfc78e379bb6ba1b268d0fb629514a0aaa983a09214eae59cc695f3b049e6c9e",
    "medium/rev-010-dynamic-clues/public/run_note.txt": "e8230987a7101811af343d030092563836f9dd7cc2ff32d36385a163180309a0",
    "hard/rev-011-virtual-instructions/public/vm11_runner": "704e0a917f7c9df67e94d57d1454f4d519c4bb4b21d9a4fabd733dd74451218c",
    "hard/rev-012-the-optimized-maze/public/maze12_optimized": "0a553d8aa962674bd9efa8816d73563253567ff47433f989daee9be9726c6efd",
    "hard/rev-013-multi-layer-transformation/public/layer13_transform": "ae4317152e246fa4f4f4165604fdbf206b69eaa90818f18658797b11094be0aa",
    "expert/rev-014-the-broken-interpreter/public/interp14_broken": "3339a7e200a855007b2c6352d59a2f4aaa933088e287c2ba626b5bf0a6c8b609",
    "expert/rev-015-the-final-reconstruction/public/final15_reconstruct": "d79ec66a3c1a439d99f8c4eed8b526642bc8941dc6d6c59f4b41b89d95aabae3",
}

EXPECTED_POINTS = {"easy": 100, "medium": 250, "hard": 500, "expert": 1000}


@pytest.fixture
def platform() -> PlatformConfig:
    return load_platform_config()


def _reverse_catalog(platform: PlatformConfig) -> CatalogLoadResult:
    result = load_all_challenges(CHALLENGES_ROOT, platform)
    assert result.errors == []
    return result


def _reverse_challenges(platform: PlatformConfig):
    return [
        item
        for item in _reverse_catalog(platform).challenges
        if item.category == CATEGORY
    ]


def _record_signature(challenge: object) -> tuple[str, str, str, str, str, str, str, str, str]:
    return (
        challenge.slug,
        challenge.description,
        challenge.scenario,
        "|".join(challenge.objectives),
        "|".join(challenge.topics),
        "|".join(challenge.tools),
        "|".join(challenge.learning_objectives),
        "|".join(challenge.tags),
        "|".join(hint.text for hint in challenge.hints),
    )


def test_reverse_catalog_has_15_challenges_and_valid_distribution(
    platform: PlatformConfig,
) -> None:
    result = _reverse_catalog(platform)
    reverse = [item for item in result.challenges if item.category == CATEGORY]
    assert [item.id for item in reverse] == [f"REV-{index:03d}" for index in range(1, 16)]
    assert check_distribution(reverse, platform, categories={CATEGORY}) == []
    assert len({item.flag for item in reverse}) == 15
    for item in reverse:
        assert item.source_dir.parent.parent == CHALLENGE_FOLDER.resolve()

    for item in reverse:
        assert item.points == EXPECTED_POINTS[item.difficulty]
        assert item.lab is None, f"{item.id} seharusnya challenge statis tanpa lab"
        assert len(item.hints) == 3
        assert [hint.sequence for hint in item.hints] == [1, 2, 3]
        assert len(item.files) >= 1
        raw_yaml = (item.source_dir / "challenge.yml").read_text(encoding="utf-8")
        assert f"category: {CATEGORY}" in raw_yaml
        assert "type: none" in raw_yaml
        assert "LKS{rev_<token>}" in item.description
        positions = [item.writeup_md.index(heading) for heading in WRITEUP_HEADINGS]
        assert positions == sorted(positions), f"{item.id}: urutan heading writeup salah"


def test_reverse_public_artifacts_match_hashes_and_elf_format(
    platform: PlatformConfig,
) -> None:
    actual_files: dict[str, str] = {}
    for item in _reverse_challenges(platform):
        for index, file_in in enumerate(item.files):
            assert file_in.absolute_path.is_file(), f"{item.id}: {file_in.storage_path} hilang"
            relative = file_in.absolute_path.relative_to(CHALLENGE_FOLDER.resolve()).as_posix()
            data = file_in.absolute_path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            actual_files[relative] = digest
            assert digest == file_in.sha256, f"{item.id}: metadata sha256 tidak cocok"
            assert item.flag.encode() not in data
            assert b"rev_phase3d" not in data, f"{item.id}: path build lokal bocor ke artefak"

            if item.id == "REV-010" and index == 1:
                assert file_in.storage_path == "public/run_note.txt"
                assert file_in.content_type == "text/plain"
                text = data.decode("utf-8")
                assert "network none" in text
                assert "read-only" in text
            else:
                assert data[:4] == b"\x7fELF", f"{item.id}: artefak utama bukan ELF"
                assert data[4] == 2 and data[5] == 1, f"{item.id}: ELF harus 64-bit little-endian"
                e_type = struct.unpack_from("<H", data, 16)[0]
                machine = struct.unpack_from("<H", data, 18)[0]
                assert e_type in (2, 3), f"{item.id}: tipe ELF tidak dikenal"
                assert machine == 62, f"{item.id}: mesin ELF harus x86-64"
                assert len(data) > 100_000, f"{item.id}: artefak ELF terlalu kecil"
                assert file_in.content_type == "application/octet-stream"

    assert actual_files == EXPECTED_ARTIFACTS


def test_reverse_metadata_writeups_and_verifiers_do_not_leak_flags(
    platform: PlatformConfig,
) -> None:
    for item in _reverse_challenges(platform):
        assert item.flag.startswith("LKS{") and item.flag.endswith("}")
        assert item.flag not in item.writeup_md
        assert item.flag not in item.description
        assert item.flag not in item.scenario
        for hint in item.hints:
            assert item.flag not in hint.text

        public_files = {
            path.relative_to(item.source_dir).as_posix()
            for path in (item.source_dir / "public").rglob("*")
            if path.is_file()
        }
        assert public_files == {file_in.storage_path for file_in in item.files}

        solution_dir = item.source_dir / "solution"
        solution_files = {
            path.relative_to(item.source_dir).as_posix()
            for path in solution_dir.rglob("*")
            if path.is_file()
        }
        assert solution_files == {"solution/WRITEUP.md", "solution/verify.py"}

        verify_source = (solution_dir / "verify.py").read_text(encoding="utf-8")
        assert item.flag not in verify_source
        assert re.search(r"LKS\{[A-Za-z0-9_\-:.@+]+\}", verify_source) is None, (
            f"{item.id}: verify.py tidak boleh memuat literal flag"
        )

        for solution_file in solution_dir.rglob("*"):
            if solution_file.is_file():
                assert item.flag.encode() not in solution_file.read_bytes(), (
                    f"{item.id}: flag literal ditemukan di "
                    f"{solution_file.relative_to(item.source_dir)}"
                )


def test_reverse_verifiers_run_and_match_flags(platform: PlatformConfig) -> None:
    for item in _reverse_challenges(platform):
        completed = subprocess.run(
            [sys.executable, str(item.source_dir / "solution" / "verify.py")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert completed.returncode == 0, f"{item.id}: {completed.stderr or completed.stdout}"
        lines = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
        assert lines and lines[-1] == item.flag, f"{item.id}: output verifier tidak cocok"
        assert completed.stderr.strip() == "", f"{item.id}: verifier menulis stderr saat sukses"


def test_reverse_verifiers_reject_tampered_artifacts(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    for item in _reverse_challenges(platform):
        copied = tmp_path / item.id
        shutil.copytree(item.source_dir, copied)
        for file_in in item.files:
            tampered = copied / file_in.storage_path
            tampered.write_bytes(b"tampered-by-test")
        completed = subprocess.run(
            [sys.executable, str(copied / "solution" / "verify.py")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert completed.returncode != 0, (
            f"{item.id}: verifier tetap menerima artefak yang diubah"
        )
        combined = completed.stdout + completed.stderr
        assert item.flag not in combined, (
            f"{item.id}: verifier tetap mencetak flag untuk artefak yang diubah"
        )
        assert "LKS{" not in completed.stdout, (
            f"{item.id}: verifier mencetak kandidat flag untuk artefak yang diubah"
        )


def test_reverse_category_alias_resolves_without_changing_platform_keys(
    platform: PlatformConfig,
) -> None:
    assert platform.resolve_category_key("reverse") == CATEGORY
    assert platform.resolve_category_key(CATEGORY) == CATEGORY
    assert platform.resolve_category_key("web") == "web"
    assert platform.resolve_category_key("forensics") == "forensics"
    assert platform.resolve_category_key("cryptography") == "cryptography"
    assert platform.resolve_category_key("not-a-category") == "not-a-category"
    assert CATEGORY in platform.category_map
    assert "reverse" not in platform.category_map


def test_partial_reverse_seed_is_idempotent_and_preserves_other_categories(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    flag_by_id = {item.id: item.flag for item in _reverse_challenges(platform)}
    reverse_ids = [f"REV-{index:03d}" for index in range(1, 16)]
    database = Database(f"sqlite:///{(tmp_path / 'reverse-seed.db').as_posix()}")
    try:
        database.create_all()
        with database.session() as db:
            for category in ("web", "forensics", "cryptography"):
                seeded = seed_catalog(
                    db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={category}
                )
                assert len(seeded.created) == 15

            user = User(
                username="alice",
                display_name="Alice",
                password_hash="not-used-in-this-test",
            )
            db.add(user)
            db.flush()
            for challenge_id, points in (("WEB-001", 100), ("FOR-001", 100), ("CRY-001", 100)):
                db.add(Solve(user_id=user.id, challenge_id=challenge_id, points_awarded=points))
            db.add(
                Challenge(
                    id="OSI-900",
                    slug="osi-900-dummy",
                    name="Dummy OSINT",
                    category="osint",
                    difficulty="easy",
                    points=100,
                    description="Challenge dummy untuk menguji seed parsial.",
                    scenario="Challenge dummy untuk menguji seed parsial.",
                    objectives=["Uji seed parsial"],
                    topics=["testing"],
                    tools=["pytest"],
                    learning_objectives=["Memastikan kategori lain tidak diubah"],
                    tags=["dummy"],
                    flag_hmac="d" * 64,
                    writeup_md="Dummy writeup.",
                    author="Test",
                    version=1,
                    is_active=True,
                )
            )
            db.commit()

            first = seed_catalog(
                db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={CATEGORY}
            )
            assert first.created == reverse_ids
            assert first.updated == []
            assert first.deactivated == []

            tracked_categories = ("web", "forensics", "cryptography", "osint")
            before = {
                category: {
                    row.id: _record_signature(row)
                    for row in db.scalars(
                        select(Challenge).where(Challenge.category == category)
                    ).all()
                }
                for category in tracked_categories
            }
            reverse_before = {
                row.id: _record_signature(row)
                for row in db.scalars(
                    select(Challenge).where(Challenge.category == CATEGORY)
                ).all()
            }

            db.add(Solve(user_id=user.id, challenge_id="REV-001", points_awarded=100))
            db.commit()

            second = seed_catalog(
                db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={CATEGORY}
            )
            assert second.created == []
            assert sorted(second.updated) == reverse_ids
            assert second.deactivated == []

            reverse_rows = db.scalars(
                select(Challenge).where(Challenge.category == CATEGORY)
            ).all()
            assert len(reverse_rows) == 15
            for row in reverse_rows:
                raw_flag = flag_by_id[row.id]
                assert verify_flag(raw_flag, row.flag_hmac, TEST_PEPPER)
                assert row.flag_hmac != raw_flag
                assert raw_flag not in row.flag_hmac
                assert _record_signature(row) == reverse_before[row.id]

            for category in tracked_categories:
                after = {
                    row.id: _record_signature(row)
                    for row in db.scalars(
                        select(Challenge).where(Challenge.category == category)
                    ).all()
                }
                assert after == before[category]
            assert db.get(Challenge, "OSI-900").is_active is True
            for challenge_id in ("WEB-001", "FOR-001", "CRY-001", "REV-001"):
                assert db.get(Solve, (user.id, challenge_id)) is not None

            assert db.scalar(select(func.count()).select_from(Challenge)) == 61
            assert db.scalar(
                select(func.count()).select_from(Hint).where(Hint.challenge_id.in_(reverse_ids))
            ) == 45
            assert db.scalar(
                select(func.count())
                .select_from(ChallengeFile)
                .where(ChallengeFile.challenge_id.in_(reverse_ids))
            ) == 16
            for category in ("web", "forensics", "cryptography", CATEGORY):
                active = db.scalar(
                    select(func.count())
                    .select_from(Challenge)
                    .where(
                        Challenge.category == category,
                        Challenge.is_active.is_(True),
                    )
                )
                assert active == 15
    finally:
        database.dispose()


def test_reverse_challenges_work_through_api_without_flag_disclosure(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    reverse = _reverse_challenges(platform)
    first = reverse[0]
    assert first.id == "REV-001"
    flag_by_id = {item.id: item.flag for item in reverse}

    settings = Settings(
        _env_file=None,
        app_env="test",
        app_name="LKS CTF Training Lab 2027",
        database_url=f"sqlite:///{(tmp_path / 'reverse-api.db').as_posix()}",
        session_secret="test-session-secret-0123456789abcdef0123456789abcdef",
        flag_pepper=TEST_PEPPER,
        frontend_origin="http://testserver",
        allow_registration=True,
        session_ttl_hours=24,
        submission_rate_limit=10,
        submission_rate_window_seconds=60,
        challenge_root=str(CHALLENGES_ROOT),
    )
    database = Database(settings.sqlalchemy_database_url)
    database.create_all()
    with database.session() as db:
        report = seed_catalog(
            db, CHALLENGES_ROOT, platform, settings.flag_pepper, categories={CATEGORY}
        )
        assert len(report.created) == 15

    application = create_app(settings=settings, database=database)
    try:
        with TestClient(application) as client:
            all_flags = list(flag_by_id.values())
            listing = client.get("/api/challenges", params={"category": CATEGORY, "limit": 50})
            assert listing.status_code == 200, listing.text
            data = listing.json()
            assert data["total"] == 15
            assert [item["id"] for item in data["items"]] == [
                f"REV-{index:03d}" for index in range(1, 16)
            ]
            assert "writeup" not in listing.text.lower()
            assert "flag_hmac" not in listing.text
            for flag in all_flags:
                assert flag not in listing.text

            detail = client.get("/api/challenges/REV-001")
            assert detail.status_code == 200, detail.text
            payload = detail.json()
            assert payload["solved"] is False
            assert payload["review_available"] is False
            assert payload["lab"] is None
            assert len(payload["files"]) == len(first.files)
            assert payload["hint_count"] == 3
            assert payload["next_hint"] is None
            assert "writeup" not in detail.text.lower()
            assert "flag_hmac" not in detail.text
            for flag in all_flags:
                assert flag not in detail.text

            locked_review = client.get("/api/challenges/REV-001/review")
            assert locked_review.status_code == 401

            register = client.post(
                "/api/auth/register",
                json={"username": "alice", "password": DEFAULT_PASSWORD},
            )
            assert register.status_code == 201, register.text

            locked_review = client.get("/api/challenges/REV-001/review")
            assert locked_review.status_code == 403
            assert locked_review.json()["error"]["code"] == "REVIEW_LOCKED"

            authed_detail = client.get("/api/challenges/REV-001")
            assert authed_detail.status_code == 200
            next_hint = authed_detail.json()["next_hint"]
            assert next_hint is not None
            assert next_hint["sequence"] == 1
            first_hint = client.post(
                f"/api/challenges/REV-001/hints/{next_hint['id']}/unlock"
            )
            assert first_hint.status_code == 200, first_hint.text
            assert first_hint.json()["hint"]["sequence"] == 1
            assert first_hint.json()["hint"]["text"] == first.hints[0].text
            for flag in all_flags:
                assert flag not in first_hint.text

            file_id = payload["files"][0]["id"]
            download = client.get(f"/api/challenges/REV-001/files/{file_id}")
            assert download.status_code == 200
            assert download.headers["content-type"].startswith("application/octet-stream")
            assert download.content == first.files[0].absolute_path.read_bytes()
            for flag in all_flags:
                assert flag.encode() not in download.content

            wrong = client.post(
                "/api/challenges/REV-001/submit",
                json={"flag": "LKS{definitely_wrong_reverse_flag}"},
            )
            assert wrong.status_code == 200
            assert wrong.json()["status"] == "incorrect"

            correct = client.post(
                "/api/challenges/REV-001/submit",
                json={"flag": first.flag},
            )
            assert correct.status_code == 200, correct.text
            assert correct.json()["status"] == "correct"
            assert correct.json()["points_awarded"] == 100
            assert first.flag not in correct.text

            solved_detail = client.get("/api/challenges/REV-001")
            assert solved_detail.status_code == 200
            assert solved_detail.json()["solved"] is True
            assert solved_detail.json()["review_available"] is True

            review = client.get("/api/challenges/REV-001/review")
            assert review.status_code == 200, review.text
            assert review.json()["challenge_id"] == "REV-001"
            assert review.json()["writeup_md"] == first.writeup_md
            for flag in all_flags:
                assert flag not in review.text
    finally:
        database.dispose()
