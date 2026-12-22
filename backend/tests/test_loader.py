from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from app.services.challenge_loader import (
    ChallengeDefinitionError,
    load_all_challenges,
    load_challenge,
)
from app.services.platform_config import PlatformConfig, load_platform_config
from tests.conftest import FIXTURE_FLAG, FIXTURE_ROOT

FIXTURE_SLUG = "web-900-fixture"


def _copy_fixture(tmp_path: Path, slug: str = FIXTURE_SLUG) -> Path:
    source = FIXTURE_ROOT / "web" / "easy" / FIXTURE_SLUG
    destination = tmp_path / "challenges" / "web" / "easy" / slug
    shutil.copytree(source, destination)
    return destination


def _rewrite_yaml(challenge_dir: Path, **changes) -> None:
    yaml_path = challenge_dir / "challenge.yml"
    data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    data.update(changes)
    yaml_path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


@pytest.fixture
def platform() -> PlatformConfig:
    return load_platform_config()


def test_valid_fixture_loads(tmp_path: Path, platform: PlatformConfig) -> None:
    challenge_dir = _copy_fixture(tmp_path)
    loaded = load_challenge(challenge_dir, platform)
    assert loaded.id == "WEB-900"
    assert loaded.points == 100
    assert len(loaded.hints) == 2
    assert loaded.lab is None
    assert FIXTURE_FLAG not in loaded.writeup_md


def test_rejects_plaintext_flag_in_public_file(tmp_path: Path, platform: PlatformConfig) -> None:
    challenge_dir = _copy_fixture(tmp_path)
    artifact = challenge_dir / "public" / "artifact.txt"
    artifact.write_text(artifact.read_text(encoding="utf-8") + f"\n{FIXTURE_FLAG}\n", encoding="utf-8")
    with pytest.raises(ChallengeDefinitionError, match="teks polos di file publik"):
        load_challenge(challenge_dir, platform)


def test_rejects_plaintext_flag_in_writeup(tmp_path: Path, platform: PlatformConfig) -> None:
    challenge_dir = _copy_fixture(tmp_path)
    writeup = challenge_dir / "solution" / "WRITEUP.md"
    writeup.write_text(writeup.read_text(encoding="utf-8") + f"\n{FIXTURE_FLAG}\n", encoding="utf-8")
    with pytest.raises(ChallengeDefinitionError, match="teks polos"):
        load_challenge(challenge_dir, platform)


def test_rejects_flag_in_description(tmp_path: Path, platform: PlatformConfig) -> None:
    challenge_dir = _copy_fixture(tmp_path)
    _rewrite_yaml(challenge_dir, description=f"Deskripsi yang membocorkan {FIXTURE_FLAG} secara langsung.")
    with pytest.raises(ChallengeDefinitionError, match="tidak boleh muncul di field description"):
        load_challenge(challenge_dir, platform)


def test_rejects_folder_and_metadata_mismatch(tmp_path: Path, platform: PlatformConfig) -> None:
    challenge_dir = _copy_fixture(tmp_path, slug="folder-salah")
    with pytest.raises(ChallengeDefinitionError, match="Lokasi folder harus"):
        load_challenge(challenge_dir, platform)


def test_rejects_wrong_points_for_difficulty(tmp_path: Path, platform: PlatformConfig) -> None:
    challenge_dir = _copy_fixture(tmp_path)
    _rewrite_yaml(challenge_dir, points=999)
    with pytest.raises(ChallengeDefinitionError, match="tidak sama dengan konfigurasi difficulty"):
        load_challenge(challenge_dir, platform)


def test_rejects_invalid_flag_format(tmp_path: Path, platform: PlatformConfig) -> None:
    challenge_dir = _copy_fixture(tmp_path)
    _rewrite_yaml(challenge_dir, flag="FLAG{tidak_sesuai_format}")
    with pytest.raises(ChallengeDefinitionError, match="Flag harus berformat LKS"):
        load_challenge(challenge_dir, platform)


def test_rejects_path_traversal_in_file_reference(tmp_path: Path, platform: PlatformConfig) -> None:
    challenge_dir = _copy_fixture(tmp_path)
    _rewrite_yaml(challenge_dir, files=[{"path": "public/../solution/WRITEUP.md", "name": "x.txt"}])
    with pytest.raises(ChallengeDefinitionError, match=r"tidak boleh absolut atau memuat '\.\.'"):
        load_challenge(challenge_dir, platform)


def test_detects_duplicate_flags_and_ids(tmp_path: Path, platform: PlatformConfig) -> None:
    first = _copy_fixture(tmp_path)
    second = _copy_fixture(tmp_path, slug="web-901-fixture")
    _rewrite_yaml(second, id="WEB-901", slug="web-901-fixture", name="Fixture Kedua")
    # Flag is intentionally duplicated. The public artifact must not contain the raw flag,
    # so the loader reaches the duplicate detection step.
    result = load_all_challenges(tmp_path / "challenges", platform)
    assert any(path == second.resolve() for path, _ in result.errors)
    assert len(result.duplicate_flags) == 1
    assert first.name == FIXTURE_SLUG
