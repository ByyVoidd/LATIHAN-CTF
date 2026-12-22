"""Load and validate challenge folders before they enter the database."""

from __future__ import annotations

import hashlib
import mimetypes
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.core.security import FLAG_PATTERN, SLUG_PATTERN, is_valid_flag_format
from app.services.platform_config import PlatformConfig

CHALLENGE_ID_PATTERN = re.compile(r"^[A-Z]{2,5}-\d{3}$")
HINT_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,15}$")
LAB_TARGET_PATTERN = re.compile(r"^(?:https?|tcp)://127\.0\.0\.1:\d{2,5}/?$")
TEXT_SCAN_CHUNK = 1024 * 1024


class ChallengeDefinitionError(ValueError):
    """A single challenge folder failed validation."""


class HintIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=HINT_ID_PATTERN.pattern)
    text: str = Field(min_length=1, max_length=1200)


class FileIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1, max_length=255)
    name: str | None = Field(default=None, max_length=160)
    content_type: str | None = Field(default=None, max_length=120)


class SolutionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    writeup: str = Field(default="solution/WRITEUP.md", min_length=1, max_length=255)
    verify: str = Field(default="solution/verify.py", min_length=1, max_length=255)


class LabIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["none", "service"] = "none"
    target: str | None = None
    compose: str | None = None


class ChallengeYaml(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str = Field(min_length=3, max_length=120)
    slug: str = Field(min_length=3, max_length=80)
    category: str = Field(min_length=2, max_length=32)
    difficulty: str = Field(min_length=2, max_length=16)
    author: str = Field(min_length=2, max_length=80)
    version: int = Field(default=1, ge=1, le=1000)
    points: int | None = Field(default=None, ge=1, le=100000)

    description: str = Field(min_length=10, max_length=4000)
    scenario: str = Field(min_length=10, max_length=4000)
    objectives: list[str] = Field(min_length=1, max_length=12)
    topics: list[str] = Field(min_length=1, max_length=20)
    tools: list[str] = Field(min_length=1, max_length=20)
    learning_objectives: list[str] = Field(min_length=1, max_length=12)
    tags: list[str] = Field(default_factory=list, max_length=20)

    hints: list[HintIn] = Field(default_factory=list, max_length=12)
    flag: str
    files: list[FileIn] = Field(default_factory=list, max_length=40)
    solution: SolutionIn = Field(default_factory=SolutionIn)
    lab: LabIn = Field(default_factory=LabIn)


@dataclass(frozen=True)
class LoadedFile:
    display_name: str
    storage_path: str
    content_type: str
    size_bytes: int
    sha256: str
    absolute_path: Path


@dataclass(frozen=True)
class LoadedHint:
    key: str
    sequence: int
    text: str


@dataclass(frozen=True)
class LoadedChallenge:
    id: str
    slug: str
    name: str
    category: str
    difficulty: str
    points: int
    description: str
    scenario: str
    objectives: list[str]
    topics: list[str]
    tools: list[str]
    learning_objectives: list[str]
    tags: list[str]
    hints: list[LoadedHint]
    flag: str
    files: list[LoadedFile]
    writeup_md: str
    lab: dict[str, Any] | None
    author: str
    version: int
    source_dir: Path


@dataclass
class CatalogLoadResult:
    challenges: list[LoadedChallenge] = field(default_factory=list)
    errors: list[tuple[Path, str]] = field(default_factory=list)
    duplicate_ids: list[str] = field(default_factory=list)
    duplicate_slugs: list[str] = field(default_factory=list)
    duplicate_flags: list[str] = field(default_factory=list)


def _safe_solution_path(challenge_dir: Path, raw: str) -> Path:
    return _safe_relative_path(challenge_dir, raw, required_prefix="solution")


def _safe_relative_path(base_dir: Path, raw: str, *, required_prefix: str | None = None) -> Path:
    if not raw or "\\" in raw or "\x00" in raw:
        raise ChallengeDefinitionError(f"Path tidak aman: {raw!r}")
    pure = PurePosixPath(raw)
    if pure.is_absolute() or ".." in pure.parts or "." in pure.parts:
        raise ChallengeDefinitionError(f"Path tidak boleh absolut atau memuat '..': {raw!r}")
    if required_prefix is not None and (not pure.parts or pure.parts[0] != required_prefix):
        raise ChallengeDefinitionError(f"Path harus berada di bawah {required_prefix}/: {raw!r}")
    if len(pure.parts) < 2:
        raise ChallengeDefinitionError(f"Path harus menunjuk file di bawah {required_prefix}/: {raw!r}")

    base_resolved = base_dir.resolve()
    target = base_resolved.joinpath(*pure.parts)
    current = base_resolved
    for part in pure.parts:
        current = current / part
        if current.is_symlink():
            raise ChallengeDefinitionError(f"Symlink tidak diizinkan: {raw!r}")
    target_resolved = target.resolve()
    try:
        target_resolved.relative_to(base_resolved)
    except ValueError as exc:
        raise ChallengeDefinitionError(f"Path keluar dari folder yang diizinkan: {raw!r}") from exc
    return target_resolved


def _file_contains_bytes(path: Path, needle: bytes) -> bool:
    overlap = max(len(needle) - 1, 0)
    previous = b""
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(TEXT_SCAN_CHUNK)
            if not chunk:
                return False
            window = previous + chunk
            if needle in window:
                return True
            previous = window[-overlap:] if overlap else b""


def _scan_for_flag(root: Path, needle: bytes) -> str | None:
    if not root.exists():
        return None
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        if path.suffix.lower() in {".pyc", ".pyo"}:
            continue
        try:
            if _file_contains_bytes(path, needle):
                return path.relative_to(root.parent).as_posix()
        except OSError:
            return path.relative_to(root.parent).as_posix()
    return None


def _find_leaked_flag(flag: str, model: ChallengeYaml) -> str | None:
    fields: list[tuple[str, Any]] = [
        ("name", model.name),
        ("description", model.description),
        ("scenario", model.scenario),
        ("author", model.author),
        ("objectives", model.objectives),
        ("topics", model.topics),
        ("tools", model.tools),
        ("learning_objectives", model.learning_objectives),
        ("tags", model.tags),
        ("hints", [hint.text for hint in model.hints]),
    ]
    for field_name, value in fields:
        if isinstance(value, list):
            if any(flag in item for item in value):
                return field_name
        elif flag in value:
            return field_name
    return None


def load_challenge(challenge_dir: Path, platform: PlatformConfig) -> LoadedChallenge:
    challenge_dir = challenge_dir.resolve()
    yaml_path = challenge_dir / "challenge.yml"
    if not yaml_path.is_file():
        raise ChallengeDefinitionError("challenge.yml tidak ditemukan.")

    try:
        raw = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ChallengeDefinitionError(f"challenge.yml tidak dapat dibaca: {exc}") from exc

    if not isinstance(raw, dict):
        raise ChallengeDefinitionError("challenge.yml harus berupa mapping YAML.")

    try:
        model = ChallengeYaml.model_validate(raw)
    except ValidationError as exc:
        first = exc.errors()[0]
        location = ".".join(str(part) for part in first.get("loc", ()))
        raise ChallengeDefinitionError(f"Schema tidak valid di {location}: {first.get('msg')}") from exc

    category = platform.category_map.get(model.category)
    if category is None:
        raise ChallengeDefinitionError(f"Kategori tidak dikenal: {model.category!r}")
    if model.difficulty not in platform.difficulties:
        raise ChallengeDefinitionError(f"Difficulty tidak dikenal: {model.difficulty!r}")

    expected_parts = (model.category, model.difficulty, model.slug)
    if (challenge_dir.parent.parent.name, challenge_dir.parent.name, challenge_dir.name) != expected_parts:
        raise ChallengeDefinitionError(
            "Lokasi folder harus challenges/<category>/<difficulty>/<slug>/ "
            f"dan cocok dengan YAML; ditemukan {challenge_dir.as_posix()!r}."
        )
    if not CHALLENGE_ID_PATTERN.fullmatch(model.id):
        raise ChallengeDefinitionError("ID harus berformat PREFIX-NNN, misalnya WEB-001.")
    if not model.id.startswith(f"{category.id_prefix}-"):
        raise ChallengeDefinitionError(
            f"ID {model.id} harus memakai prefix {category.id_prefix} untuk kategori {model.category}."
        )
    if not SLUG_PATTERN.fullmatch(model.slug):
        raise ChallengeDefinitionError("Slug hanya boleh huruf kecil, angka, dan tanda hubung.")

    points = platform.difficulty_points(model.difficulty)
    if model.points is not None and model.points != points:
        raise ChallengeDefinitionError(
            f"points {model.points} tidak sama dengan konfigurasi difficulty {model.difficulty} ({points})."
        )

    if not is_valid_flag_format(model.flag) or not FLAG_PATTERN.fullmatch(model.flag):
        raise ChallengeDefinitionError("Flag harus berformat LKS{...} dengan isi 4-80 karakter yang diizinkan.")

    leak_field = _find_leaked_flag(model.flag, model)
    if leak_field:
        raise ChallengeDefinitionError(f"Flag tidak boleh muncul di field {leak_field}.")

    hint_keys = [hint.id for hint in model.hints]
    if len(set(hint_keys)) != len(hint_keys):
        raise ChallengeDefinitionError("ID hint harus unik dalam satu challenge.")

    public_dir = challenge_dir / "public"
    if public_dir.exists() and public_dir.is_symlink():
        raise ChallengeDefinitionError("Folder public tidak boleh berupa symlink.")

    loaded_files: list[LoadedFile] = []
    seen_paths: set[str] = set()
    for file_in in model.files:
        target = _safe_relative_path(challenge_dir, file_in.path, required_prefix="public")
        if not target.is_file():
            raise ChallengeDefinitionError(f"File publik tidak ditemukan: {file_in.path}")
        rel = target.relative_to(challenge_dir.resolve()).as_posix()
        if rel in seen_paths:
            raise ChallengeDefinitionError(f"File publik duplikat: {file_in.path}")
        seen_paths.add(rel)

        display_name = file_in.name or target.name
        if (
            not display_name
            or len(display_name) > 160
            or "/" in display_name
            or "\\" in display_name
            or display_name in {".", ".."}
            or any(ord(ch) < 32 for ch in display_name)
        ):
            raise ChallengeDefinitionError(f"Nama file tampilan tidak valid: {display_name!r}")

        size = target.stat().st_size
        if size <= 0:
            raise ChallengeDefinitionError(f"File publik kosong: {file_in.path}")
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        content_type = file_in.content_type or mimetypes.guess_type(display_name)[0] or "application/octet-stream"
        loaded_files.append(
            LoadedFile(
                display_name=display_name,
                storage_path=rel,
                content_type=content_type,
                size_bytes=size,
                sha256=digest,
                absolute_path=target,
            )
        )

    writeup_path = _safe_solution_path(challenge_dir, model.solution.writeup)
    verify_path = _safe_solution_path(challenge_dir, model.solution.verify)
    if not writeup_path.is_file():
        raise ChallengeDefinitionError(f"Writeup tidak ditemukan: {model.solution.writeup}")
    if not verify_path.is_file():
        raise ChallengeDefinitionError(f"Verifier tidak ditemukan: {model.solution.verify}")
    writeup_md = writeup_path.read_text(encoding="utf-8")
    if len(writeup_md.strip()) < 40:
        raise ChallengeDefinitionError("Writeup terlalu pendek untuk menjelaskan solusi.")

    if model.lab.type == "service":
        if not model.lab.target or not LAB_TARGET_PATTERN.fullmatch(model.lab.target):
            raise ChallengeDefinitionError("Lab service harus memiliki target loopback 127.0.0.1.")
        if not model.lab.compose:
            raise ChallengeDefinitionError("Lab service harus memiliki file compose.")
        compose_path = _safe_relative_path(challenge_dir, model.lab.compose, required_prefix="lab")
        if not compose_path.is_file():
            raise ChallengeDefinitionError(f"File compose lab tidak ditemukan: {model.lab.compose}")
        lab_payload: dict[str, Any] | None = {
            "type": "service",
            "target": model.lab.target,
            "compose": compose_path.relative_to(challenge_dir).as_posix(),
        }
    else:
        if model.lab.target or model.lab.compose:
            raise ChallengeDefinitionError("Lab bertipe none tidak boleh memiliki target atau compose.")
        if not loaded_files:
            raise ChallengeDefinitionError("Challenge non-lab harus memiliki minimal satu file publik.")
        lab_payload = None

    flag_bytes = model.flag.encode("utf-8")
    leaked_public = _scan_for_flag(public_dir, flag_bytes) if public_dir.exists() else None
    if leaked_public:
        raise ChallengeDefinitionError(
            f"Flag muncul sebagai teks polos di file publik {leaked_public}; sembunyikan atau enkode flag."
        )
    leaked_solution = _scan_for_flag(challenge_dir / "solution", flag_bytes)
    if leaked_solution:
        raise ChallengeDefinitionError(
            f"Flag muncul sebagai teks polos di {leaked_solution}; writeup dan verifier harus memperoleh flag tanpa menulisnya literal."
        )

    return LoadedChallenge(
        id=model.id,
        slug=model.slug,
        name=model.name,
        category=model.category,
        difficulty=model.difficulty,
        points=points,
        description=model.description.strip(),
        scenario=model.scenario.strip(),
        objectives=[item.strip() for item in model.objectives],
        topics=[item.strip() for item in model.topics],
        tools=[item.strip() for item in model.tools],
        learning_objectives=[item.strip() for item in model.learning_objectives],
        tags=[item.strip() for item in model.tags],
        hints=[
            LoadedHint(key=hint.id, sequence=index, text=hint.text.strip())
            for index, hint in enumerate(model.hints, start=1)
        ],
        flag=model.flag,
        files=loaded_files,
        writeup_md=writeup_md,
        lab=lab_payload,
        author=model.author,
        version=model.version,
        source_dir=challenge_dir,
    )


def load_all_challenges(challenge_root: Path, platform: PlatformConfig) -> CatalogLoadResult:
    root = challenge_root.resolve()
    result = CatalogLoadResult()
    if not root.is_dir():
        result.errors.append((root, "Folder challenge tidak ditemukan."))
        return result

    challenge_dirs = sorted({path.parent.resolve() for path in root.glob("*/*/*/challenge.yml")})
    if not challenge_dirs:
        result.errors.append((root, "Tidak ada challenge.yml di bawah challenges/<category>/<difficulty>/<slug>/."))
        return result

    for challenge_dir in challenge_dirs:
        try:
            loaded = load_challenge(challenge_dir, platform)
            result.challenges.append(loaded)
        except ChallengeDefinitionError as exc:
            result.errors.append((challenge_dir, str(exc)))

    ids: dict[str, Path] = {}
    slugs: dict[str, Path] = {}
    flags: dict[str, Path] = {}
    for loaded in result.challenges:
        if loaded.id in ids:
            result.duplicate_ids.append(loaded.id)
            result.errors.append((loaded.source_dir, f"ID duplikat: {loaded.id}"))
        ids[loaded.id] = loaded.source_dir
        if loaded.slug in slugs:
            result.duplicate_slugs.append(loaded.slug)
            result.errors.append((loaded.source_dir, f"Slug duplikat: {loaded.slug}"))
        slugs[loaded.slug] = loaded.source_dir
        if loaded.flag in flags:
            result.duplicate_flags.append(loaded.id)
            result.errors.append((loaded.source_dir, "Flag duplikat dengan challenge lain."))
        flags[loaded.flag] = loaded.source_dir

    result.challenges.sort(key=lambda c: c.id)
    return result


def check_distribution(
    challenges: list[LoadedChallenge],
    platform: PlatformConfig,
    *,
    categories: set[str] | None = None,
) -> list[str]:
    errors: list[str] = []
    for category in platform.sorted_categories:
        if categories is not None and category.key not in categories:
            continue
        for difficulty in platform.difficulty_order:
            expected = platform.difficulties[difficulty].per_category
            actual = sum(
                1
                for item in challenges
                if item.category == category.key and item.difficulty == difficulty
            )
            if actual != expected:
                errors.append(
                    f"{category.key}/{difficulty}: ditemukan {actual}, seharusnya {expected}."
                )
    return errors
