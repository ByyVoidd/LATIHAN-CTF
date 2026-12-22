from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml
from sqlalchemy import func, select

from app.db.session import Database
from app.models import Challenge, Solve, User
from app.services.challenge_loader import (
    ChallengeDefinitionError,
    check_distribution,
    load_all_challenges,
    load_challenge,
)
from app.services.platform_config import PlatformConfig, load_platform_config
from app.services.seed_service import seed_catalog, validate_catalog
from tests.conftest import FIXTURE_ROOT

ROOT = Path(__file__).resolve().parents[2]
CHALLENGES_ROOT = ROOT / "challenges"
TEST_PEPPER = "phase3a-test-pepper-0123456789abcdef0123456789abcdef"


@pytest.fixture
def platform() -> PlatformConfig:
    return load_platform_config()


def _copy_fixture(tmp_path: Path) -> Path:
    source = FIXTURE_ROOT / "web" / "easy" / "web-900-fixture"
    destination = tmp_path / "challenges" / "web" / "easy" / "web-900-fixture"
    shutil.copytree(source, destination)
    return destination


def _rewrite_yaml(challenge_dir: Path, **changes) -> None:
    yaml_path = challenge_dir / "challenge.yml"
    data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    data.update(changes)
    yaml_path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def test_web_catalog_has_15_challenges_and_valid_distribution(platform: PlatformConfig) -> None:
    result = load_all_challenges(CHALLENGES_ROOT, platform)
    assert result.errors == []
    web = [item for item in result.challenges if item.category == "web"]
    assert [item.id for item in web] == [f"WEB-{index:03d}" for index in range(1, 16)]
    assert check_distribution(web, platform, categories={"web"}) == []
    for item in web:
        assert len(item.hints) >= 1
        assert item.flag.startswith("LKS{")
        for heading in (
            "1. Challenge Overview",
            "2. Objective",
            "3. Initial Observation",
            "4. Hypothesis",
            "5. Analysis",
            "6. Tools Used",
            "7. Solution Explanation",
            "8. Verification",
            "9. Learning Points",
        ):
            assert heading in item.writeup_md, f"{item.id} missing {heading}"


def test_web_014_and_web_015_load_with_lab_metadata(platform: PlatformConfig) -> None:
    cases = {
        "web-014-guestbook-ghost": ("WEB-014", "http://127.0.0.1:18114", "bot.txt"),
        "web-015-legacy-guard-new-door": ("WEB-015", "http://127.0.0.1:18115", "onboarding.txt"),
    }
    for slug, (challenge_id, target, public_file) in cases.items():
        difficulty = "expert"
        challenge_dir = CHALLENGES_ROOT / "web" / difficulty / slug
        loaded = load_challenge(challenge_dir, platform)
        assert loaded.id == challenge_id
        assert loaded.difficulty == "expert"
        assert loaded.points == 1000
        assert loaded.lab == {
            "type": "service",
            "target": target,
            "compose": "lab/compose.yml",
        }
        assert (challenge_dir / "lab" / "app.py").is_file()
        assert (challenge_dir / "lab" / "compose.yml").is_file()
        assert any(item.storage_path == f"public/{public_file}" for item in loaded.files)
        assert loaded.flag not in loaded.writeup_md
        for public in (challenge_dir / "public").iterdir():
            if public.is_file():
                assert loaded.flag.encode() not in public.read_bytes()


def test_lab_compose_validation_rejects_missing_and_unsafe_paths(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    challenge_dir = _copy_fixture(tmp_path)
    _rewrite_yaml(
        challenge_dir,
        lab={"type": "service", "target": "http://127.0.0.1:18199", "compose": "lab/compose.yml"},
    )
    with pytest.raises(ChallengeDefinitionError, match="File compose lab tidak ditemukan"):
        load_challenge(challenge_dir, platform)

    (challenge_dir / "lab").mkdir()
    (challenge_dir / "lab" / "compose.yml").write_text("services: {}\n", encoding="utf-8")
    _rewrite_yaml(
        challenge_dir,
        lab={"type": "service", "target": "http://0.0.0.0:18199", "compose": "lab/compose.yml"},
    )
    with pytest.raises(ChallengeDefinitionError, match="target loopback 127.0.0.1"):
        load_challenge(challenge_dir, platform)

    _rewrite_yaml(
        challenge_dir,
        lab={
            "type": "service",
            "target": "http://127.0.0.1:18199",
            "compose": "lab/../solution/WRITEUP.md",
        },
    )
    with pytest.raises(ChallengeDefinitionError, match=r"tidak boleh absolut atau memuat '\.\.'"):
        load_challenge(challenge_dir, platform)


def test_partial_web_seed_is_idempotent_and_preserves_other_categories(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    database = Database(f"sqlite:///{(tmp_path / 'partial-seed.db').as_posix()}")
    try:
        database.create_all()
        with database.session() as db:
            # Start with the legacy fixture, then seed only the Web category.
            fixture_report = seed_catalog(
                db,
                FIXTURE_ROOT,
                platform,
                TEST_PEPPER,
                allow_incomplete=True,
            )
            assert fixture_report.created == ["WEB-900"]

            result, errors = validate_catalog(CHALLENGES_ROOT, platform, categories={"web"})
            assert errors == []
            assert len(result.challenges) == 15

            first = seed_catalog(
                db,
                CHALLENGES_ROOT,
                platform,
                TEST_PEPPER,
                categories={"web"},
            )
            assert len(first.created) == 15
            assert first.updated == []
            assert first.deactivated == ["WEB-900"]
            assert db.get(Challenge, "WEB-900").is_active is False

            # Simulate progress and an active challenge from an unfinished category.
            user = User(username="alice", display_name="Alice", password_hash="not-used-in-this-test")
            db.add(user)
            db.flush()
            db.add(Solve(user_id=user.id, challenge_id="WEB-001", points_awarded=100))
            db.add(
                Challenge(
                    id="FOR-900",
                    slug="for-900-dummy",
                    name="Dummy Forensics",
                    category="forensics",
                    difficulty="easy",
                    points=100,
                    description="Challenge dummy untuk menguji seed parsial.",
                    scenario="Challenge dummy untuk menguji seed parsial.",
                    objectives=["Uji seed parsial"],
                    topics=["testing"],
                    tools=["pytest"],
                    learning_objectives=["Memastikan kategori lain tidak diubah"],
                    tags=["dummy"],
                    flag_hmac="a" * 64,
                    writeup_md="Dummy writeup.",
                    author="Test",
                    version=1,
                    is_active=True,
                )
            )
            db.commit()

            second = seed_catalog(
                db,
                CHALLENGES_ROOT,
                platform,
                TEST_PEPPER,
                categories={"web"},
            )
            assert second.created == []
            assert sorted(second.updated) == [f"WEB-{index:03d}" for index in range(1, 16)]
            assert db.get(Challenge, "FOR-900").is_active is True
            assert db.get(Challenge, "WEB-900").is_active is False
            solve = db.get(Solve, (user.id, "WEB-001"))
            assert solve is not None
            assert solve.points_awarded == 100

            active_web = db.scalar(
                select(func.count()).select_from(Challenge).where(
                    Challenge.category == "web", Challenge.is_active.is_(True)
                )
            )
            assert active_web == 15
            total_rows = db.scalar(select(func.count()).select_from(Challenge))
            assert total_rows == 17  # 15 web + WEB-900 fixture + FOR-900 dummy
    finally:
        database.dispose()
