from __future__ import annotations

import hashlib
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.config import Settings
from app.core.security import verify_flag
from app.db.session import Database
from app.factory import create_app
from app.models import Attempt, Challenge, ChallengeFile, Hint, HintUnlock, Solve, User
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
CATEGORY = "pwn"
CHALLENGE_FOLDER = CHALLENGES_ROOT / CATEGORY
OTHER_CATEGORIES = ("web", "forensics", "cryptography", "reverse-engineering")
TEST_PEPPER = "phase3e-test-pepper-0123456789abcdef0123456789abcdef"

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

# SHA-256 artefak publik Phase 3E. Tes ini mendeteksi perubahan atau
# kehilangan artefak yang tidak disengaja, termasuk file kebijakan lab.
EXPECTED_ARTIFACTS = {
    "easy/pwn-001-the-unsafe-input/public/unsafe_input": "052fbc3e36d933c12a61f40342d644e00284604d2625a2de6152012f6d0aaf57",
    "easy/pwn-002-stack-boundary/public/stack_boundary": "2ed3077e30b295c8e2e9d48d8e18f1f94cedbfdc277d3d01fb94a49c584b2f93",
    "easy/pwn-003-integer-confusion/public/integer_confusion": "a0b1697abaa1e371a53b082d28d4fc98602e0071f6304b30aa4fd890dcfe620c",
    "easy/pwn-004-format-string-mystery/public/format_string_mystery": "8d7992e9c740da95ebda2568f73f8dbd81dbc2dbe39f432652706e05e66196bd",
    "easy/pwn-005-the-missing-check/public/missing_check": "e7f80cd60c522b8cd3ceab098ab76487ba482cbbad82c743a2b903bd4fa8ec89",
    "medium/pwn-006-return-address-puzzle/public/return_address_puzzle": "8a947c207bcaf3948e38a498d213e92442484cbc81d7b333755c25320c5aef00",
    "medium/pwn-007-canary-watcher/public/canary_watcher": "8a809a929989aa8140011a19fd19e55f08951ab3eee8ae58d77817bf247696ce",
    "medium/pwn-008-nx-is-watching/public/nx_is_watching": "8448788b2910f975cf8ff23100eb250ffa772a3a5f428e70cb5766dc74271096",
    "medium/pwn-009-pie-address-puzzle/public/pie_address_puzzle": "4268d36d2f20a5ec71035311df64beedfcf4dd5973628c2ee90052f68e6d6d6b",
    "medium/pwn-010-heap-records/public/heap_records": "f11fc1670984a905a94a9d5b90973e062486f626782ae418d7bcc216c215e53c",
    "hard/pwn-011-memory-management-maze/public/memory_management_maze": "6a73faa25e82786d9b341ca72a7529887c947b30d67a62bbb0d5612cb4fb395d",
    "hard/pwn-012-rop-concept-lab/public/rop_concept_lab": "b5922345c603a53bdd7f52ea257c4a733fa0bc3d163718fbac002d0c7c6ea10f",
    "hard/pwn-013-binary-mitigation-challenge/public/binary_mitigation": "0cd390550ba986cd91a108fbbec4e882fd23b7ff311a2a7d2d890009395217a8",
    "expert/pwn-014-the-isolated-exploit-lab/public/isolated_lab": "db1dc2923ba02ed3ad669865ff05d0bd96a9921f36ba8ef4a08253e5e7002a6f",
    "expert/pwn-014-the-isolated-exploit-lab/public/lab_policy.txt": "a51e85a20ec93d6009c5e002616c5f29898d477a1cc2f42712f37e7199d70292",
    "expert/pwn-015-pwn-mastery/public/pwn_mastery": "555b6278df31a9b16a5b7eea8bbb326af0992211015384e3df5ddfe6a32511a4",
}

EXPECTED_POINTS = {"easy": 100, "medium": 250, "hard": 500, "expert": 1000}

EXPECTED_ELF_TYPES = {
    **{f"PWN-{index:03d}": 2 for index in range(1, 9)},
    "PWN-009": 3,
    "PWN-010": 2,
    "PWN-011": 2,
    "PWN-012": 2,
    "PWN-013": 3,
    "PWN-014": 2,
    "PWN-015": 3,
}

FULL_RELRO_IDS = {"PWN-009", "PWN-013", "PWN-015"}
NX_DISABLED_IDS = {"PWN-001"}

EXPECTED_MAGICS = {
    "PWN-001": b"PWN001UI",
    "PWN-002": b"PWN002SB",
    "PWN-003": b"PWN003IC",
    "PWN-004": b"PWN004FS",
    "PWN-005": b"PWN005MC",
    "PWN-006": b"PWN006RA",
    "PWN-007": b"PWN007CW",
    "PWN-008": b"PWN008NX",
    "PWN-009": b"PWN009PZ",
    "PWN-010": b"PWN010HR",
    "PWN-011": b"PWN011MM",
    "PWN-012": b"PWN012RC",
    "PWN-013": b"PWN013BM",
    "PWN-014": b"PWN014IL",
    "PWN-015": b"PWN015PM",
}

PT_DYNAMIC = 2
PT_GNU_STACK = 0x6474E551
PT_GNU_RELRO = 0x6474E552
PF_X = 0x1
DT_NULL = 0
DT_FLAGS = 30
DT_FLAGS_1 = 0x6FFFFFFB
DF_BIND_NOW = 0x8
DF_1_NOW = 0x1


@pytest.fixture
def platform() -> PlatformConfig:
    return load_platform_config()


def _catalog(platform: PlatformConfig) -> CatalogLoadResult:
    result = load_all_challenges(CHALLENGES_ROOT, platform)
    assert result.errors == []
    return result


def _pwn_challenges(platform: PlatformConfig):
    return [
        item
        for item in _catalog(platform).challenges
        if item.category == CATEGORY
    ]


def _record_signature(challenge: Any) -> tuple[str, str, str, str, str, str, str, str, str]:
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


def _elf_profile(data: bytes) -> tuple[int, bool, bool]:
    """Return (e_type, nx_enabled, full_relro) for an ELF64 x86-64 artifact."""
    header = struct.unpack_from("<16sHHIQQQIHHHHHH", data, 0)
    e_type = header[1]
    e_phoff = header[5]
    e_phentsize = header[9]
    e_phnum = header[10]
    assert e_phentsize == 56

    stack_flags: int | None = None
    has_relro = False
    dynamic_offset = 0
    dynamic_size = 0
    for index in range(e_phnum):
        p_type, p_flags, p_offset, _vaddr, _paddr, p_filesz, _memsz, _align = (
            struct.unpack_from("<IIQQQQQQ", data, e_phoff + index * e_phentsize)
        )
        if p_type == PT_GNU_STACK:
            stack_flags = p_flags
        elif p_type == PT_GNU_RELRO:
            has_relro = True
        elif p_type == PT_DYNAMIC:
            dynamic_offset, dynamic_size = p_offset, p_filesz

    assert stack_flags is not None, "ELF harus memiliki program header GNU_STACK"
    nx_enabled = (stack_flags & PF_X) == 0
    bind_now = False
    now_flag = False
    if dynamic_size:
        for entry_offset in range(dynamic_offset, dynamic_offset + dynamic_size, 16):
            tag, value = struct.unpack_from("<QQ", data, entry_offset)
            if tag == DT_NULL:
                break
            if tag == DT_FLAGS and value & DF_BIND_NOW:
                bind_now = True
            if tag == DT_FLAGS_1 and value & DF_1_NOW:
                now_flag = True
    full_relro = has_relro and bind_now and now_flag
    return e_type, nx_enabled, full_relro


def test_pwn_catalog_has_15_challenges_and_valid_distribution(
    platform: PlatformConfig,
) -> None:
    result = _catalog(platform)
    pwn = [item for item in result.challenges if item.category == CATEGORY]
    assert [item.id for item in pwn] == [f"PWN-{index:03d}" for index in range(1, 16)]
    assert check_distribution(pwn, platform, categories={CATEGORY}) == []
    assert len({item.flag for item in pwn}) == 15
    for item in pwn:
        assert item.source_dir.parent.parent == CHALLENGE_FOLDER.resolve()

    for item in pwn:
        assert item.points == EXPECTED_POINTS[item.difficulty]
        assert item.lab is None, f"{item.id} seharusnya challenge offline tanpa lab"
        assert len(item.hints) == 3
        assert [hint.sequence for hint in item.hints] == [1, 2, 3]
        assert len(item.files) >= 1
        raw_yaml = (item.source_dir / "challenge.yml").read_text(encoding="utf-8")
        assert f"category: {CATEGORY}" in raw_yaml
        assert "type: none" in raw_yaml
        assert "LKS{pwn_<token>}" in item.description
        positions = [item.writeup_md.index(heading) for heading in WRITEUP_HEADINGS]
        assert positions == sorted(positions), f"{item.id}: urutan heading writeup salah"

    assert sum(len(item.files) for item in pwn) == 16


def test_pwn_public_artifacts_match_hashes_and_elf_format(
    platform: PlatformConfig,
) -> None:
    actual_files: dict[str, str] = {}
    for item in _pwn_challenges(platform):
        token = item.flag[len("LKS{pwn_") : -1]
        for file_in in item.files:
            assert file_in.absolute_path.is_file(), f"{item.id}: {file_in.storage_path} hilang"
            relative = file_in.absolute_path.relative_to(CHALLENGE_FOLDER.resolve()).as_posix()
            data = file_in.absolute_path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            actual_files[relative] = digest
            assert digest == file_in.sha256, f"{item.id}: metadata sha256 tidak cocok"
            assert item.flag.encode() not in data
            assert token.encode("ascii") not in data
            assert b"pwn_phase3e" not in data, f"{item.id}: path build lokal bocor ke artefak"
            assert b"phase3e" not in data, f"{item.id}: label fase internal bocor ke artefak"

            if item.id == "PWN-014" and file_in.storage_path == "public/lab_policy.txt":
                assert file_in.content_type == "text/plain"
                text = data.decode("utf-8")
                for marker in (
                    "target=127.0.0.1:18114",
                    "network=internal",
                    "internet=blocked",
                    "host_mount=none",
                    "docker_socket=none",
                    "read_only=true",
                    "cap_drop=ALL",
                    "no_new_privileges=true",
                    "run_as=non-root",
                    "publish=127.0.0.1:18114",
                ):
                    assert marker in text
                continue

            assert data[:4] == b"\x7fELF", f"{item.id}: artefak utama bukan ELF"
            assert data[4] == 2 and data[5] == 1, f"{item.id}: ELF harus 64-bit little-endian"
            e_type, nx_enabled, full_relro = _elf_profile(data)
            e_machine = struct.unpack_from("<H", data, 18)[0]
            assert e_type == EXPECTED_ELF_TYPES[item.id], f"{item.id}: tipe ELF tidak sesuai"
            assert e_machine == 62, f"{item.id}: mesin ELF harus x86-64"
            assert len(data) > 100_000, f"{item.id}: artefak ELF terlalu kecil"
            assert nx_enabled is (item.id not in NX_DISABLED_IDS), (
                f"{item.id}: status NX tidak sesuai profil"
            )
            assert full_relro is (item.id in FULL_RELRO_IDS), (
                f"{item.id}: status RELRO penuh tidak sesuai profil"
            )
            magic = EXPECTED_MAGICS[item.id]
            assert data.count(magic) == 1, f"{item.id}: blob magic harus muncul tepat sekali"
            assert file_in.content_type == "application/octet-stream"

    assert actual_files == EXPECTED_ARTIFACTS


def test_pwn_metadata_writeups_and_verifiers_do_not_leak_flags(
    platform: PlatformConfig,
) -> None:
    for item in _pwn_challenges(platform):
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


def test_pwn_verifiers_run_and_match_flags(platform: PlatformConfig) -> None:
    for item in _pwn_challenges(platform):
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


def test_pwn_verifiers_reject_tampered_artifacts(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    for item in _pwn_challenges(platform):
        copied = tmp_path / item.id
        shutil.copytree(item.source_dir, copied)
        artifact = next(
            file_in
            for file_in in item.files
            if file_in.content_type == "application/octet-stream"
        )
        artifact_path = copied / artifact.storage_path
        original = artifact_path.read_bytes()
        magic = EXPECTED_MAGICS[item.id]
        offset = original.index(magic)

        # Perubahan satu byte di badan blob harus ditolak oleh checksum.
        damaged = bytearray(original)
        damaged[offset + 20] ^= 0x01
        artifact_path.write_bytes(bytes(damaged))
        checksum_run = subprocess.run(
            [sys.executable, str(copied / "solution" / "verify.py")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert checksum_run.returncode != 0, (
            f"{item.id}: verifier menerima blob yang checksum-nya rusak"
        )
        assert "LKS{" not in checksum_run.stdout
        artifact_path.write_bytes(original)

        # Kerusakan seluruh file publik juga harus membuat verifier gagal.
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


def test_pwn_category_registration_and_existing_aliases_preserved(
    platform: PlatformConfig,
) -> None:
    assert CATEGORY in platform.category_map
    pwn = platform.category_map[CATEGORY]
    assert pwn.id_prefix == "PWN"
    assert pwn.order == 5
    assert platform.resolve_category_key("pwn") == "pwn"
    assert platform.resolve_category_key("reverse") == "reverse-engineering"
    assert platform.resolve_category_key("reverse-engineering") == "reverse-engineering"
    assert platform.resolve_category_key("web") == "web"
    assert platform.resolve_category_key("forensics") == "forensics"
    assert platform.resolve_category_key("cryptography") == "cryptography"
    assert platform.resolve_category_key("not-a-category") == "not-a-category"
    assert "reverse" not in platform.category_map


def test_partial_pwn_seed_is_idempotent_and_preserves_other_categories(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    flag_by_id = {item.id: item.flag for item in _pwn_challenges(platform)}
    pwn_ids = [f"PWN-{index:03d}" for index in range(1, 16)]
    database = Database(f"sqlite:///{(tmp_path / 'pwn-seed.db').as_posix()}")
    try:
        database.create_all()
        with database.session() as db:
            for category in OTHER_CATEGORIES:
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
            for challenge_id, points in (
                ("WEB-001", 100),
                ("FOR-001", 100),
                ("CRY-001", 100),
                ("REV-001", 100),
            ):
                db.add(Solve(user_id=user.id, challenge_id=challenge_id, points_awarded=points))
            db.add(Attempt(user_id=user.id, challenge_id="WEB-001", is_correct=False))
            web_hint_id = db.scalar(
                select(Hint.id).where(Hint.challenge_id == "WEB-001", Hint.sequence == 1)
            )
            assert web_hint_id is not None
            db.add(HintUnlock(user_id=user.id, hint_id=web_hint_id))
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
            assert first.created == pwn_ids
            assert first.updated == []
            assert first.deactivated == []

            db.add(Solve(user_id=user.id, challenge_id="PWN-001", points_awarded=100))
            db.add(Attempt(user_id=user.id, challenge_id="PWN-001", is_correct=False))
            pwn_hint_id = db.scalar(
                select(Hint.id).where(Hint.challenge_id == "PWN-001", Hint.sequence == 1)
            )
            assert pwn_hint_id is not None
            db.add(HintUnlock(user_id=user.id, hint_id=pwn_hint_id))
            db.commit()

            tracked_categories = (*OTHER_CATEGORIES, "osint")
            before = {
                category: {
                    row.id: _record_signature(row)
                    for row in db.scalars(
                        select(Challenge).where(Challenge.category == category)
                    ).all()
                }
                for category in tracked_categories
            }
            pwn_before = {
                row.id: _record_signature(row)
                for row in db.scalars(
                    select(Challenge).where(Challenge.category == CATEGORY)
                ).all()
            }

            second = seed_catalog(
                db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={CATEGORY}
            )
            assert second.created == []
            assert sorted(second.updated) == pwn_ids
            assert second.deactivated == []

            pwn_rows = db.scalars(
                select(Challenge).where(Challenge.category == CATEGORY)
            ).all()
            assert len(pwn_rows) == 15
            for row in pwn_rows:
                raw_flag = flag_by_id[row.id]
                assert verify_flag(raw_flag, row.flag_hmac, TEST_PEPPER)
                assert row.flag_hmac != raw_flag
                assert raw_flag not in row.flag_hmac
                assert _record_signature(row) == pwn_before[row.id]

            for category in tracked_categories:
                after = {
                    row.id: _record_signature(row)
                    for row in db.scalars(
                        select(Challenge).where(Challenge.category == category)
                    ).all()
                }
                assert after == before[category]
            assert db.get(Challenge, "OSI-900").is_active is True
            for challenge_id in ("WEB-001", "FOR-001", "CRY-001", "REV-001", "PWN-001"):
                assert db.get(Solve, (user.id, challenge_id)) is not None
            assert db.get(User, user.id) is not None

            assert db.scalar(select(func.count()).select_from(Challenge)) == 76
            assert db.scalar(
                select(func.count()).select_from(Attempt).where(Attempt.user_id == user.id)
            ) == 2
            assert db.scalar(
                select(func.count())
                .select_from(HintUnlock)
                .where(HintUnlock.user_id == user.id)
            ) == 2
            assert db.scalar(
                select(func.count()).select_from(Hint).where(Hint.challenge_id.in_(pwn_ids))
            ) == 45
            assert db.scalar(
                select(func.count())
                .select_from(ChallengeFile)
                .where(ChallengeFile.challenge_id.in_(pwn_ids))
            ) == 16
            for category in (*OTHER_CATEGORIES, CATEGORY):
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


def test_pwn_challenges_work_through_api_without_flag_disclosure(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    pwn = _pwn_challenges(platform)
    first = pwn[0]
    assert first.id == "PWN-001"
    flag_by_id = {item.id: item.flag for item in pwn}

    settings = Settings(
        _env_file=None,
        app_env="test",
        app_name="LKS CTF Training Lab 2027",
        database_url=f"sqlite:///{(tmp_path / 'pwn-api.db').as_posix()}",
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
                f"PWN-{index:03d}" for index in range(1, 16)
            ]
            assert "writeup" not in listing.text.lower()
            assert "flag_hmac" not in listing.text
            for flag in all_flags:
                assert flag not in listing.text

            detail = client.get("/api/challenges/PWN-001")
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

            expert_detail = client.get("/api/challenges/PWN-014")
            assert expert_detail.status_code == 200, expert_detail.text
            assert expert_detail.json()["lab"] is None
            assert len(expert_detail.json()["files"]) == 2
            assert "flag_hmac" not in expert_detail.text
            for flag in all_flags:
                assert flag not in expert_detail.text

            locked_review = client.get("/api/challenges/PWN-001/review")
            assert locked_review.status_code == 401

            register = client.post(
                "/api/auth/register",
                json={"username": "alice", "password": DEFAULT_PASSWORD},
            )
            assert register.status_code == 201, register.text

            locked_review = client.get("/api/challenges/PWN-001/review")
            assert locked_review.status_code == 403
            assert locked_review.json()["error"]["code"] == "REVIEW_LOCKED"

            authed_detail = client.get("/api/challenges/PWN-001")
            assert authed_detail.status_code == 200
            next_hint = authed_detail.json()["next_hint"]
            assert next_hint is not None
            assert next_hint["sequence"] == 1
            first_hint = client.post(
                f"/api/challenges/PWN-001/hints/{next_hint['id']}/unlock"
            )
            assert first_hint.status_code == 200, first_hint.text
            assert first_hint.json()["hint"]["sequence"] == 1
            assert first_hint.json()["hint"]["text"] == first.hints[0].text
            for flag in all_flags:
                assert flag not in first_hint.text

            file_id = payload["files"][0]["id"]
            download = client.get(f"/api/challenges/PWN-001/files/{file_id}")
            assert download.status_code == 200
            assert download.headers["content-type"].startswith("application/octet-stream")
            assert download.content == first.files[0].absolute_path.read_bytes()
            for flag in all_flags:
                assert flag.encode() not in download.content

            wrong = client.post(
                "/api/challenges/PWN-001/submit",
                json={"flag": "LKS{definitely_wrong_pwn_flag}"},
            )
            assert wrong.status_code == 200
            assert wrong.json()["status"] == "incorrect"

            correct = client.post(
                "/api/challenges/PWN-001/submit",
                json={"flag": first.flag},
            )
            assert correct.status_code == 200, correct.text
            assert correct.json()["status"] == "correct"
            assert correct.json()["points_awarded"] == 100
            assert first.flag not in correct.text

            solved_detail = client.get("/api/challenges/PWN-001")
            assert solved_detail.status_code == 200
            assert solved_detail.json()["solved"] is True
            assert solved_detail.json()["review_available"] is True

            review = client.get("/api/challenges/PWN-001/review")
            assert review.status_code == 200, review.text
            assert review.json()["challenge_id"] == "PWN-001"
            assert review.json()["writeup_md"] == first.writeup_md
            for flag in all_flags:
                assert flag not in review.text
    finally:
        database.dispose()
