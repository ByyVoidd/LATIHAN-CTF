from __future__ import annotations

import hashlib
import re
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
TEST_PEPPER = "phase3b-test-pepper-0123456789abcdef0123456789abcdef"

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

# SHA-256 dari artefak publik Phase 3B yang sudah commit. Tes ini memastikan
# tidak ada artefak yang berubah atau hilang tanpa pembaruan yang disengaja.
EXPECTED_ARTIFACTS = {
    "easy/for-001-double-identity/public/field_sample.jpg": "2c60eab1473615d419f0d24a5b1a44db9ccc5bcf8317cab0d16404b3bc177132",
    "easy/for-001-double-identity/public/triage_note.txt": "b8baa9165459747ba509d2fda739ba4328eefea367c080bcfac99206500eab64",
    "easy/for-002-lens-never-lies/public/checkpoint_photo.jpg": "b00ff8dcbb3128feced2974cc081068e9e915d24745266795358c5cbb9fc3e45",
    "easy/for-002-lens-never-lies/public/photo_brief.txt": "7310565376c167af2d5f500b0c2c8e166c8e7f7d9ce9447e6c35a8b2a678a177",
    "easy/for-003-postscript-payload/public/handbook.png": "59c456a01974a5d82252217803e03b4c6ecefe8255226035e76a8f99bb39e02a",
    "easy/for-003-postscript-payload/public/intake.txt": "8ad707f77aa14eb6c9ec51e9a559200e3c14da16cc80717dbb087967b728e0d9",
    "easy/for-004-strings-in-the-noise/public/readme.txt": "7dc848c158b17d5c4672bd015e36facbd57d53bff4ed2ddfabf75a8e75245957",
    "easy/for-004-strings-in-the-noise/public/sensor_dump.bin": "a299596a06748438efc113e5cb7ee2a8873f5152e48ac098e9f34bc1e4fd89dd",
    "easy/for-005-one-byte-off/public/bundle/allowlist.conf": "d18cc7570816884de121ba8c28d3e04daf54933d9c506c7056e5b07acd95e4be",
    "easy/for-005-one-byte-off/public/bundle/collector.conf": "afd7f285a33554b142c030b238d31b162456ceaf5bc29a9e006000672623cf92",
    "easy/for-005-one-byte-off/public/bundle/retention.conf": "d331924a56bc1d8422ed5024e8336f632cfa741ba47f2efc92859c050a24e17c",
    "easy/for-005-one-byte-off/public/bundle/transport.conf": "0c968c6b87ce769b8cb12a3d0c6b8067ae4980d8d4ca1ae63b96aceb4ffbed5b",
    "easy/for-005-one-byte-off/public/manifest.sha256": "14d897f3f32b976808c41b57f7ff823f964c6c6f439b6692539edf430b438ed0",
    "easy/for-005-one-byte-off/public/triage_note.txt": "7ffa14cef8e46ada67115b836290912df58014db195ed4beb9968383fa8c6b8b",
    "medium/for-006-three-broken-pieces/public/backup.zip.001": "e5812ce6107baf78ef7c14a91cc96c46d01e4c9ae111673911aee4b6483e9429",
    "medium/for-006-three-broken-pieces/public/backup.zip.002": "f12334d924cf75b916a66b7f96d2f2610293be9ee5b49fab2b0997c30e407e33",
    "medium/for-006-three-broken-pieces/public/backup.zip.003": "ca692927f6b224eb2352c2bda52fd98bbd3a071456b1f29dcdf3d17d0dd5d859",
    "medium/for-006-three-broken-pieces/public/handover.txt": "e17122052be1bef2b62ab71e5483e616c7ee3d55aa8c1b8479d3553815116aad",
    "medium/for-007-report-that-wasnt/public/incident_report.docx": "297673e1372dcfa4e47d139b288d05ae116c4ef828c76d06141aad5df9eef761",
    "medium/for-007-report-that-wasnt/public/request.txt": "3f1a39a7dd0bb0ce8a8ef28ab30de80d6fc10165b9f9c54a785cc41696995a59",
    "medium/for-008-orphan-in-the-zip/public/evidence_bundle.zip": "7090253baaff9eb665c6f046554c0c47a1b270d7fb13d037d01adce91cfa66f5",
    "medium/for-008-orphan-in-the-zip/public/notes.txt": "095e859fcf194d6e55bd313064382c063444780daec27cdd47f4194c568bd6d5",
    "medium/for-009-midnight-sudo/public/auth.log": "b197811569e53770fd85ebbf16253530a9f83cf2fb75c452ba6af8c5c139d576",
    "medium/for-009-midnight-sudo/public/syslog": "58fc42f1a2dd5d5a698e62a7142954922c71cd35cd002bc2010ce2c6d2e24e14",
    "medium/for-009-midnight-sudo/public/triage.txt": "749d89f7bed5479d07122a334c5b41df4a3f9b15f161d575f18c7cda9b1341fa",
    "medium/for-010-event-4624/public/README.txt": "970aeb1089d247706b4a5d30aad4d32ee15531773bbb288895e4352da298f0a6",
    "medium/for-010-event-4624/public/security_events.xml": "c2cda056cecb8df5d83737abbf0286cf4c84ed86584339fac2d4882b40749b3c",
    "hard/for-011-last-tab-open/public/History": "515f7b6fbb61dc15b401bc3087b72ed6869f9709bb023517f9d2b0998cb306f8",
    "hard/for-011-last-tab-open/public/browser_note.txt": "faea4726b83dbf911a47bde93396936a41c03f0be9341b776689fbe5be3a7f85",
    "hard/for-012-packet-drop/public/capture.pcap": "122ae22fd49da09d86ca115c3ef8761cfed08aa8f050b5681c511447783a4f87",
    "hard/for-012-packet-drop/public/capture_notes.txt": "0520d5085e58d33188af14a9cfa79d2cfd98550d0578bf894cc9dac45cf29cc9",
    "hard/for-013-whisper-in-the-query/public/case_note.txt": "09154fa56f84ba0213dec4c20adc04fd244fe8ab52051ccdb5715e53c0d32eda",
    "hard/for-013-whisper-in-the-query/public/dns_http.pcap": "d406ce1b6d3a1786c3894859dc038046ffe6525991072dacd2582d280cb9fb4c",
    "expert/for-014-clockwork-alibi/public/History": "6f8ef528d822fe6a6ac941613527c66a57b2b7b3de871ef19f5947ab0e1232e0",
    "expert/for-014-clockwork-alibi/public/auth.log": "97693edcdb1a1a52f2f274b307a7b3bb7bbd927fdc11dc3843121ca9a8c12867",
    "expert/for-014-clockwork-alibi/public/events_export.xml": "f926283b2767310c44368b3ee21f32df5fd502a4ac7bdb5c72d0dd72245f6008",
    "expert/for-014-clockwork-alibi/public/site_note.txt": "6588d982d602c6c52710978b9eb546b41e2fe6d45693375c5075325a7f567933",
    "expert/for-015-four-corners/public/History": "01f2eaf64d2fbd64568585ddcac0bc1e29477d811484481951f58910ac0ae0f6",
    "expert/for-015-four-corners/public/auth.log": "87556e0d59b6b5aed7bb72b674d72e7b4237b3facc5ca5d686782ece1c405d1e",
    "expert/for-015-four-corners/public/capture.pcap": "9f9f7a7e27323a3a5b9c74c1d244b302092583cf6ce6579fc38fe3be7a905f80",
    "expert/for-015-four-corners/public/case_brief.txt": "3a011048c1a7bd5ccdd30195020b1058023ba6b98ca4d24c551aeca482ace410",
    "expert/for-015-four-corners/public/report.docx": "bea5faf4d3c579a9dd306efa8f9ba0d4b69bd827bafc068c1aaf40c1b96ea785",
}

EXPECTED_POINTS = {"easy": 100, "medium": 250, "hard": 500, "expert": 1000}


@pytest.fixture
def platform() -> PlatformConfig:
    return load_platform_config()


def _forensics_catalog(platform: PlatformConfig) -> CatalogLoadResult:
    result = load_all_challenges(CHALLENGES_ROOT, platform)
    assert result.errors == []
    return result


def _forensics_challenges(platform: PlatformConfig):
    return [item for item in _forensics_catalog(platform).challenges if item.category == "forensics"]


def _record_signature(challenge: object) -> tuple[str, str]:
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


def test_forensics_catalog_has_15_challenges_and_valid_distribution(platform: PlatformConfig) -> None:
    result = _forensics_catalog(platform)
    forensics = [item for item in result.challenges if item.category == "forensics"]
    assert [item.id for item in forensics] == [f"FOR-{index:03d}" for index in range(1, 16)]
    assert check_distribution(forensics, platform, categories={"forensics"}) == []
    assert len({item.flag for item in forensics}) == 15

    for item in forensics:
        assert item.points == EXPECTED_POINTS[item.difficulty]
        assert item.lab is None, f"{item.id} seharusnya challenge statis tanpa lab"
        assert len(item.hints) >= 3
        assert [hint.sequence for hint in item.hints] == list(range(1, len(item.hints) + 1))
        assert len(item.files) >= 2
        raw_yaml = (item.source_dir / "challenge.yml").read_text(encoding="utf-8")
        assert "type: none" in raw_yaml
        for heading in WRITEUP_HEADINGS:
            assert heading in item.writeup_md, f"{item.id} missing {heading}"


def test_forensics_public_artifacts_match_committed_hashes(platform: PlatformConfig) -> None:
    actual_files: dict[str, str] = {}
    for item in _forensics_challenges(platform):
        for file_in in item.files:
            assert file_in.absolute_path.is_file(), f"{item.id}: {file_in.storage_path} hilang"
            relative = file_in.absolute_path.relative_to(CHALLENGES_ROOT / "forensics").as_posix()
            digest = hashlib.sha256(file_in.absolute_path.read_bytes()).hexdigest()
            actual_files[relative] = digest
            assert digest == file_in.sha256, f"{item.id}: metadata sha256 tidak cocok"
    assert actual_files == EXPECTED_ARTIFACTS


def test_forensics_metadata_writeups_and_verifiers_do_not_leak_flags(
    platform: PlatformConfig,
) -> None:
    for item in _forensics_challenges(platform):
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


def test_forensics_verifiers_run_and_match_flags(platform: PlatformConfig) -> None:
    for item in _forensics_challenges(platform):
        completed = subprocess.run(
            [sys.executable, str(item.source_dir / "solution" / "verify.py")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert completed.returncode == 0, f"{item.id}: {completed.stderr or completed.stdout}"
        lines = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
        assert lines and lines[-1] == item.flag, f"{item.id}: output verifier tidak cocok"


def test_partial_forensics_seed_is_idempotent_and_preserves_web_progress(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    flag_by_id = {item.id: item.flag for item in _forensics_challenges(platform)}
    database = Database(f"sqlite:///{(tmp_path / 'forensics-seed.db').as_posix()}")
    try:
        database.create_all()
        with database.session() as db:
            web_seed = seed_catalog(db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={"web"})
            assert len(web_seed.created) == 15

            user = User(username="alice", display_name="Alice", password_hash="not-used-in-this-test")
            db.add(user)
            db.flush()
            db.add(Solve(user_id=user.id, challenge_id="WEB-001", points_awarded=100))
            db.add(
                Challenge(
                    id="CRY-900",
                    slug="cry-900-dummy",
                    name="Dummy Cryptography",
                    category="cryptography",
                    difficulty="easy",
                    points=100,
                    description="Challenge dummy untuk menguji seed parsial.",
                    scenario="Challenge dummy untuk menguji seed parsial.",
                    objectives=["Uji seed parsial"],
                    topics=["testing"],
                    tools=["pytest"],
                    learning_objectives=["Memastikan kategori lain tidak diubah"],
                    tags=["dummy"],
                    flag_hmac="b" * 64,
                    writeup_md="Dummy writeup.",
                    author="Test",
                    version=1,
                    is_active=True,
                )
            )
            db.commit()

            first = seed_catalog(db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={"forensics"})
            assert first.created == [f"FOR-{index:03d}" for index in range(1, 16)]
            assert first.updated == []
            assert first.deactivated == []

            db.add(Solve(user_id=user.id, challenge_id="FOR-001", points_awarded=100))
            db.commit()

            forensics_before = {
                row.id: _record_signature(row)
                for row in db.scalars(select(Challenge).where(Challenge.category == "forensics")).all()
            }
            second = seed_catalog(db, CHALLENGES_ROOT, platform, TEST_PEPPER, categories={"forensics"})
            assert second.created == []
            assert sorted(second.updated) == [f"FOR-{index:03d}" for index in range(1, 16)]
            assert second.deactivated == []

            for row in db.scalars(select(Challenge).where(Challenge.category == "forensics")).all():
                raw_flag = flag_by_id[row.id]
                assert verify_flag(raw_flag, row.flag_hmac, TEST_PEPPER)
                assert row.flag_hmac != raw_flag
                assert raw_flag not in row.flag_hmac
                assert _record_signature(row) == forensics_before[row.id]

            assert db.get(Challenge, "WEB-001").is_active is True
            assert db.get(Challenge, "CRY-900").is_active is True
            assert db.get(Solve, (user.id, "WEB-001")) is not None
            assert db.get(Solve, (user.id, "FOR-001")) is not None

            active_web = db.scalar(
                select(func.count()).select_from(Challenge).where(
                    Challenge.category == "web", Challenge.is_active.is_(True)
                )
            )
            active_forensics = db.scalar(
                select(func.count()).select_from(Challenge).where(
                    Challenge.category == "forensics", Challenge.is_active.is_(True)
                )
            )
            assert active_web == 15
            assert active_forensics == 15
            assert db.scalar(select(func.count()).select_from(Challenge)) == 31
    finally:
        database.dispose()


def test_forensics_challenges_work_through_api_without_flag_disclosure(
    tmp_path: Path, platform: PlatformConfig
) -> None:
    forensics = _forensics_challenges(platform)
    first = forensics[0]
    assert first.id == "FOR-001"
    flag_by_id = {item.id: item.flag for item in forensics}

    settings = Settings(
        _env_file=None,
        app_env="test",
        app_name="LKS CTF Training Lab 2027",
        database_url=f"sqlite:///{(tmp_path / 'forensics-api.db').as_posix()}",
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
        report = seed_catalog(db, CHALLENGES_ROOT, platform, settings.flag_pepper, categories={"forensics"})
        assert len(report.created) == 15

    application = create_app(settings=settings, database=database)
    try:
        with TestClient(application) as client:
            all_flags = list(flag_by_id.values())
            listing = client.get("/api/challenges", params={"category": "forensics", "limit": 50})
            assert listing.status_code == 200, listing.text
            data = listing.json()
            assert data["total"] == 15
            assert [item["id"] for item in data["items"]] == [f"FOR-{index:03d}" for index in range(1, 16)]
            assert "writeup" not in listing.text.lower()
            assert "flag_hmac" not in listing.text
            for flag in all_flags:
                assert flag not in listing.text

            detail = client.get("/api/challenges/FOR-001")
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

            locked_review = client.get("/api/challenges/FOR-001/review")
            assert locked_review.status_code == 401

            register = client.post(
                "/api/auth/register",
                json={"username": "alice", "password": DEFAULT_PASSWORD},
            )
            assert register.status_code == 201, register.text

            locked_review = client.get("/api/challenges/FOR-001/review")
            assert locked_review.status_code == 403
            assert locked_review.json()["error"]["code"] == "REVIEW_LOCKED"

            authed_detail = client.get("/api/challenges/FOR-001")
            assert authed_detail.status_code == 200
            next_hint = authed_detail.json()["next_hint"]
            assert next_hint is not None
            assert next_hint["sequence"] == 1
            first_hint = client.post(
                f"/api/challenges/FOR-001/hints/{next_hint['id']}/unlock"
            )
            assert first_hint.status_code == 200, first_hint.text
            assert first_hint.json()["hint"]["sequence"] == 1

            file_id = payload["files"][0]["id"]
            download = client.get(f"/api/challenges/FOR-001/files/{file_id}")
            assert download.status_code == 200
            assert download.headers["content-type"].startswith("application/octet-stream")
            assert download.content == first.files[0].absolute_path.read_bytes()
            for flag in all_flags:
                assert flag.encode() not in download.content

            wrong = client.post(
                "/api/challenges/FOR-001/submit",
                json={"flag": "LKS{definitely_wrong_forensics_flag}"},
            )
            assert wrong.status_code == 200
            assert wrong.json()["status"] == "incorrect"

            correct = client.post(
                "/api/challenges/FOR-001/submit",
                json={"flag": first.flag},
            )
            assert correct.status_code == 200, correct.text
            assert correct.json()["status"] == "correct"
            assert correct.json()["points_awarded"] == 100
            assert first.flag not in correct.text

            solved_detail = client.get("/api/challenges/FOR-001")
            assert solved_detail.status_code == 200
            assert solved_detail.json()["solved"] is True
            assert solved_detail.json()["review_available"] is True

            review = client.get("/api/challenges/FOR-001/review")
            assert review.status_code == 200, review.text
            assert review.json()["challenge_id"] == "FOR-001"
            assert review.json()["writeup_md"] == first.writeup_md
            for flag in all_flags:
                assert flag not in review.text
    finally:
        database.dispose()
