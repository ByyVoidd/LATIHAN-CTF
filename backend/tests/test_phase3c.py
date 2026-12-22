from __future__ import annotations

import hashlib
import re
import shutil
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
from app.models import Challenge, Solve, User
from app.services.challenge_loader import CatalogLoadResult, check_distribution, load_all_challenges
from app.services.platform_config import PlatformConfig, load_platform_config
from app.services.seed_service import seed_catalog
from tests.conftest import DEFAULT_PASSWORD

ROOT = Path(__file__).resolve().parents[2]
CHALLENGES_ROOT = ROOT / "challenges"
TEST_PEPPER = "phase3c-test-pepper-0123456789abcdef0123456789abcdef"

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

# SHA-256 artefak publik Phase 3C yang sudah dibuat. Tes ini mendeteksi
# perubahan atau kehilangan artefak yang tidak disengaja.
EXPECTED_ARTIFACTS = {
    "easy/cry-001-alphabet-in-disguise/public/intercept.txt": "c29ef1c407b4bfa692efb8ca5c28fa328505bb06fff62bdae655f2cf49b6c39e",
    "easy/cry-002-the-reversed-message/public/route_message.txt": "74348893f81a56bdeceecd8fe7d79f591683507ce66f66aa1a9bd66b7e8ee05a",
    "easy/cry-003-hexadecimal-whisper/public/transmission.txt": "bfbbf211f0c00303e96bc59eb200fa9d33b76563c0ca02b38437697a8b083011",
    "easy/cry-004-repeating-pattern/public/burst.bin": "e9e6681f58e975711c184aa3087784651031b90d3f6e2da71df3316895a0c304",
    "easy/cry-004-repeating-pattern/public/capture_note.txt": "36b87ad19b4a5187cd0d145bc52ddce84d26b37748540a6c2be3b1c27839d920",
    "easy/cry-005-the-forgotten-key/public/wrapped_blob.txt": "b32f138c423bc3c6964cb7b3a72d56503887d041c3c676f0e201cb74abfc5f64",
    "medium/cry-006-repeating-key/public/brief.txt": "97947505254386febdec04ae4939931bf4fd6747cdd1a9384d59da4e6f3c3814",
    "medium/cry-006-repeating-key/public/cipher.bin": "ec13524857e2d61da2e6c67808b590b4306263804f2a04d0b12438493ced4e71",
    "medium/cry-007-frequency-evidence/public/cipher.txt": "366967006f492b0d1dea298294b6c52f6a853ac52396896eadd1db6333c69eaa",
    "medium/cry-007-frequency-evidence/public/notes.txt": "b7abfcfa3377ae30aa6ed7e05569e33e1cdc7f397ab01b88c8af500a5f120ca5",
    "medium/cry-008-rsa-public-clue/public/rsa_case.txt": "3b5af01d6eb82ab2f67e2d97177e9aeb7613b994893c51cbdbe78f197570a22f",
    "medium/cry-009-the-nonce-reuse/public/nonce_case.txt": "c162052a6ea0752d6247b37b620694fd3786091837378a9c4ddd9be8402f0237",
    "medium/cry-010-hash-or-cipher/public/candidates.txt": "4bd7b3897faa3930426fd19fcd3993f3e3a3c0a64f62d20d9b901efecd6a6f42",
    "medium/cry-010-hash-or-cipher/public/digests.txt": "77792a2b0c97dfd41724e5fed469871cc82249da44ddc90f54e0545f12541e23",
    "hard/cry-011-broken-padding/public/case.txt": "041eee3689530b7bb68bf633e8f4d500add14db5986ef6c25c1be9089cd64bb5",
    "hard/cry-011-broken-padding/public/transcript.json": "ba78bf24630cdd68d9b5cd863369ceb6b413c9f27c3e175e42691767e641414e",
    "hard/cry-012-rsa-factorization-puzzle/public/modulus.txt": "0481b63f52935a14bbbc0d58b4ff9ba99cea7d8ae9404b879d0c994bcd1b6d88",
    "hard/cry-013-signature-under-suspicion/public/bundle.json": "f6f7cb42dcb53e4549dddaa76275fbc34cc668290798833f730ac30c6b4bf1d7",
    "expert/cry-014-the-weak-randomness/public/tokens.json": "8f6e70e698eba0c1dd5d92857a5521efbb6ea9af1b57fbc71eb38aef53c73cbe",
    "expert/cry-015-cryptographic-chain-reaction/public/brief.txt": "3764ec3181c8bcfe71f015801b71bd01d3ee65625742b60bf953bd80d47b1f17",
    "expert/cry-015-cryptographic-chain-reaction/public/case_bundle.json": "628dd574862ab198a5cbea1b3a0069df90e781acda0a846f3ba4483eb31e1cc7",
}

EXPECTED_POINTS = {"easy": 100, "medium": 250, "hard": 500, "expert": 1000}


@pytest.fixture
def platform() -> PlatformConfig:
    return load_platform_config()


def _crypto_catalog(platform: PlatformConfig) -> CatalogLoadResult:
    result = load_all_challenges(CHALLENGES_ROOT, platform)
    assert result.errors == []
    return result


def _crypto_challenges(platform: PlatformConfig):
    return [item for item in _crypto_catalog(platform).challenges if item.category == "cryptography"]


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


def test_crypto_catalog_has_15_challenges_and_valid_distribution(platform: PlatformConfig) -> None:
    result = _crypto_catalog(platform)
    crypto = [item for item in result.challenges if item.category == "cryptography"]
    assert [item.id for item in crypto] == [f"CRY-{index:03d}" for index in range(1, 16)]
    assert check_distribution(crypto, platform, categories={"cryptography"}) == []
    assert len({item.flag for item in crypto}) == 15

    for item in crypto:
        assert item.points == EXPECTED_POINTS[item.difficulty]
        assert item.lab is None, f"{item.id} seharusnya challenge statis tanpa lab"
        assert len(item.hints) >= 3
        assert [hint.sequence for hint in item.hints] == list(range(1, len(item.hints) + 1))
        assert len(item.files) >= 1
        raw_yaml = (item.source_dir / "challenge.yml").read_text(encoding="utf-8")
        assert "category: cryptography" in raw_yaml
        assert "type: none" in raw_yaml
        for heading in WRITEUP_HEADINGS:
            assert heading in item.writeup_md, f"{item.id} missing {heading}"


def test_crypto_public_artifacts_match_committed_hashes(platform: PlatformConfig) -> None:
    actual_files: dict[str, str] = {}
    for item in _crypto_challenges(platform):
        for file_in in item.files:
            assert file_in.absolute_path.is_file(), f"{item.id}: {file_in.storage_path} hilang"
            relative = file_in.absolute_path.relative_to(CHALLENGES_ROOT / "cryptography").as_posix()
            digest = hashlib.sha256(file_in.absolute_path.read_bytes()).hexdigest()
            actual_files[relative] = digest
            assert digest == file_in.sha256, f"{item.id}: metadata sha256 tidak cocok"
    assert actual_files == EXPECTED_ARTIFACTS


def test_crypto_metadata_writeups_and_verifiers_do_not_leak_flags(
    platform: PlatformConfig,
) -> None:
    for item in _crypto_challenges(platform):
        assert item.flag.startswith("LKS{") and item.flag.endswith("}")
        assert item.writeup_md.strip()
        assert item.flag not in item.writeup_md
        assert item.flag not in item.description
        assert item.flag not in item.scenario
        for hint in item.hints:
            assert item.flag not in hint.text

        positions = [item.writeup_md.index(heading) for heading in WRITEUP_HEADINGS]
        assert positions == sorted(positions), f"{item.id}: urutan heading writeup salah"

        for file_in in item.files:
            assert item.flag.encode() not in file_in.absolute_path.read_bytes(), (
                f"{item.id}: flag literal ditemukan di {file_in.storage_path}"
            )

        solution_dir = item.source_dir / "solution"
        verify_source = (solution_dir / "verify.py").read_text(encoding="utf-8")
        assert item.flag not in verify_source
        assert re.search(r"LKS\{[A-Za-z0-9_\-:.@+]+\}", verify_source) is None, (
            f"{item.id}: verify.py tidak boleh memuat literal flag"
        )

        for solution_file in solution_dir.rglob("*"):
            if solution_file.is_file():
                assert item.flag.encode() not in solution_file.read_bytes(), (
                    f"{item.id}: flag literal ditemukan di {solution_file.relative_to(item.source_dir)}"
                )


def test_crypto_verifiers_run_and_match_flags(platform: PlatformConfig) -> None:
    for item in _crypto_challenges(platform):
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


def test_crypto_verifiers_reject_tampered_artifacts(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    for item in _crypto_challenges(platform):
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
        assert item.flag not in completed.stdout, (
            f"{item.id}: verifier tetap mencetak flag untuk artefak yang diubah"
        )


def test_partial_crypto_seed_is_idempotent_and_preserves_other_categories(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    flag_by_id = {item.id: item.flag for item in _crypto_challenges(platform)}
    database = Database(f"sqlite:///{(tmp_path / 'crypto-seed.db').as_posix()}")
    try:
        database.create_all()
        with database.session() as db:
            web_seed = seed_catalog(db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={"web"})
            assert len(web_seed.created) == 15
            forensics_seed = seed_catalog(
                db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={"forensics"}
            )
            assert len(forensics_seed.created) == 15

            user = User(username="alice", display_name="Alice", password_hash="not-used-in-this-test")
            db.add(user)
            db.flush()
            db.add(Solve(user_id=user.id, challenge_id="WEB-001", points_awarded=100))
            db.add(Solve(user_id=user.id, challenge_id="FOR-001", points_awarded=100))
            db.add(
                Challenge(
                    id="REV-900",
                    slug="rev-900-dummy",
                    name="Dummy Reverse Engineering",
                    category="reverse-engineering",
                    difficulty="easy",
                    points=100,
                    description="Challenge dummy untuk menguji seed parsial.",
                    scenario="Challenge dummy untuk menguji seed parsial.",
                    objectives=["Uji seed parsial"],
                    topics=["testing"],
                    tools=["pytest"],
                    learning_objectives=["Memastikan kategori lain tidak diubah"],
                    tags=["dummy"],
                    flag_hmac="c" * 64,
                    writeup_md="Dummy writeup.",
                    author="Test",
                    version=1,
                    is_active=True,
                )
            )
            db.commit()

            first = seed_catalog(
                db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={"cryptography"}
            )
            assert first.created == [f"CRY-{index:03d}" for index in range(1, 16)]
            assert first.updated == []
            assert first.deactivated == []

            web_before = {
                row.id: _record_signature(row)
                for row in db.scalars(select(Challenge).where(Challenge.category == "web")).all()
            }
            forensics_before = {
                row.id: _record_signature(row)
                for row in db.scalars(select(Challenge).where(Challenge.category == "forensics")).all()
            }
            crypto_before = {
                row.id: _record_signature(row)
                for row in db.scalars(
                    select(Challenge).where(Challenge.category == "cryptography")
                ).all()
            }

            db.add(Solve(user_id=user.id, challenge_id="CRY-001", points_awarded=100))
            db.commit()

            second = seed_catalog(
                db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={"cryptography"}
            )
            assert second.created == []
            assert sorted(second.updated) == [f"CRY-{index:03d}" for index in range(1, 16)]
            assert second.deactivated == []

            for row in db.scalars(select(Challenge).where(Challenge.category == "cryptography")).all():
                raw_flag = flag_by_id[row.id]
                assert verify_flag(raw_flag, row.flag_hmac, TEST_PEPPER)
                assert row.flag_hmac != raw_flag
                assert raw_flag not in row.flag_hmac
                assert _record_signature(row) == crypto_before[row.id]

            for category, before in (
                ("web", web_before),
                ("forensics", forensics_before),
            ):
                after = {
                    row.id: _record_signature(row)
                    for row in db.scalars(
                        select(Challenge).where(Challenge.category == category)
                    ).all()
                }
                assert after == before

            assert db.get(Challenge, "REV-900").is_active is True
            assert db.get(Solve, (user.id, "WEB-001")) is not None
            assert db.get(Solve, (user.id, "FOR-001")) is not None
            assert db.get(Solve, (user.id, "CRY-001")) is not None

            for category in ("web", "forensics", "cryptography"):
                active = db.scalar(
                    select(func.count()).select_from(Challenge).where(
                        Challenge.category == category, Challenge.is_active.is_(True)
                    )
                )
                assert active == 15
            assert db.scalar(select(func.count()).select_from(Challenge)) == 46
    finally:
        database.dispose()


def test_crypto_challenges_work_through_api_without_flag_disclosure(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    crypto = _crypto_challenges(platform)
    first = crypto[0]
    assert first.id == "CRY-001"
    flag_by_id = {item.id: item.flag for item in crypto}

    settings = Settings(
        _env_file=None,
        app_env="test",
        app_name="LKS CTF Training Lab 2027",
        database_url=f"sqlite:///{(tmp_path / 'crypto-api.db').as_posix()}",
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
            db, CHALLENGES_ROOT, platform, settings.flag_pepper, categories={"cryptography"}
        )
        assert len(report.created) == 15

    application = create_app(settings=settings, database=database)
    try:
        with TestClient(application) as client:
            all_flags = list(flag_by_id.values())
            listing = client.get("/api/challenges", params={"category": "cryptography", "limit": 50})
            assert listing.status_code == 200, listing.text
            data = listing.json()
            assert data["total"] == 15
            assert [item["id"] for item in data["items"]] == [
                f"CRY-{index:03d}" for index in range(1, 16)
            ]
            assert "writeup" not in listing.text.lower()
            assert "flag_hmac" not in listing.text
            for flag in all_flags:
                assert flag not in listing.text

            detail = client.get("/api/challenges/CRY-001")
            assert detail.status_code == 200, detail.text
            payload = detail.json()
            assert payload["solved"] is False
            assert payload["review_available"] is False
            assert payload["lab"] is None
            assert len(payload["files"]) == len(first.files)
            assert payload["hint_count"] >= 3
            assert payload["next_hint"] is None
            assert "writeup" not in detail.text.lower()
            assert "flag_hmac" not in detail.text
            for flag in all_flags:
                assert flag not in detail.text

            locked_review = client.get("/api/challenges/CRY-001/review")
            assert locked_review.status_code == 401

            register = client.post(
                "/api/auth/register",
                json={"username": "alice", "password": DEFAULT_PASSWORD},
            )
            assert register.status_code == 201, register.text

            locked_review = client.get("/api/challenges/CRY-001/review")
            assert locked_review.status_code == 403
            assert locked_review.json()["error"]["code"] == "REVIEW_LOCKED"

            authed_detail = client.get("/api/challenges/CRY-001")
            assert authed_detail.status_code == 200
            next_hint = authed_detail.json()["next_hint"]
            assert next_hint is not None
            assert next_hint["sequence"] == 1
            first_hint = client.post(
                f"/api/challenges/CRY-001/hints/{next_hint['id']}/unlock"
            )
            assert first_hint.status_code == 200, first_hint.text
            assert first_hint.json()["hint"]["sequence"] == 1

            file_id = payload["files"][0]["id"]
            download = client.get(f"/api/challenges/CRY-001/files/{file_id}")
            assert download.status_code == 200
            assert download.headers["content-type"].startswith("application/octet-stream")
            assert download.content == first.files[0].absolute_path.read_bytes()
            for flag in all_flags:
                assert flag.encode() not in download.content

            wrong = client.post(
                "/api/challenges/CRY-001/submit",
                json={"flag": "LKS{definitely_wrong_crypto_flag}"},
            )
            assert wrong.status_code == 200
            assert wrong.json()["status"] == "incorrect"

            correct = client.post(
                "/api/challenges/CRY-001/submit",
                json={"flag": first.flag},
            )
            assert correct.status_code == 200, correct.text
            assert correct.json()["status"] == "correct"
            assert correct.json()["points_awarded"] == 100
            assert first.flag not in correct.text

            solved_detail = client.get("/api/challenges/CRY-001")
            assert solved_detail.status_code == 200
            assert solved_detail.json()["solved"] is True
            assert solved_detail.json()["review_available"] is True

            review = client.get("/api/challenges/CRY-001/review")
            assert review.status_code == 200, review.text
            assert review.json()["challenge_id"] == "CRY-001"
            assert review.json()["writeup_md"] == first.writeup_md
            for flag in all_flags:
                assert flag not in review.text
    finally:
        database.dispose()
