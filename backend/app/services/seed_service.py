from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_flag, utcnow
from app.models import Challenge, ChallengeFile, Hint, HintUnlock
from app.services.challenge_loader import (
    CatalogLoadResult,
    check_distribution,
    load_all_challenges,
)
from app.services.platform_config import PlatformConfig


class CatalogValidationError(ValueError):
    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("Katalog challenge tidak valid:\n- " + "\n- ".join(errors))


@dataclass
class SeedReport:
    created: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    deactivated: list[str] = field(default_factory=list)
    total_challenges: int = 0
    total_hints: int = 0
    total_files: int = 0


def _category_for_error(path: Path, root: Path) -> str | None:
    try:
        relative = path.resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    return relative.parts[0] if relative.parts else None


def validate_catalog(
    challenge_root: Path,
    platform: PlatformConfig,
    *,
    allow_incomplete: bool = False,
    categories: set[str] | None = None,
) -> tuple[CatalogLoadResult, list[str]]:
    unknown = sorted((categories or set()) - set(platform.category_map))
    if unknown:
        raise CatalogValidationError([f"Kategori tidak dikenal: {', '.join(unknown)}."])

    result = load_all_challenges(challenge_root, platform)
    if categories is None:
        selected = result.challenges
        raw_errors = result.errors
    else:
        root = challenge_root.resolve()
        selected = [item for item in result.challenges if item.category in categories]
        raw_errors = [
            (path, message)
            for path, message in result.errors
            if _category_for_error(path, root) in categories
        ]
    errors = [f"{path}: {message}" for path, message in raw_errors]
    if not raw_errors and not allow_incomplete:
        errors.extend(check_distribution(selected, platform, categories=categories))
    filtered = CatalogLoadResult(
        challenges=selected,
        errors=raw_errors,
        duplicate_ids=list(result.duplicate_ids),
        duplicate_slugs=list(result.duplicate_slugs),
        duplicate_flags=list(result.duplicate_flags),
    )
    return filtered, errors


def _apply_challenge_fields(challenge: Challenge, loaded, points: int, flag_hmac: str) -> None:
    challenge.slug = loaded.slug
    challenge.name = loaded.name
    challenge.category = loaded.category
    challenge.difficulty = loaded.difficulty
    challenge.points = points
    challenge.description = loaded.description
    challenge.scenario = loaded.scenario
    challenge.objectives = loaded.objectives
    challenge.topics = loaded.topics
    challenge.tools = loaded.tools
    challenge.learning_objectives = loaded.learning_objectives
    challenge.tags = loaded.tags
    challenge.flag_hmac = flag_hmac
    challenge.flag_format_version = 1
    challenge.writeup_md = loaded.writeup_md
    challenge.lab_json = loaded.lab
    challenge.author = loaded.author
    challenge.version = loaded.version
    challenge.is_active = True
    challenge.updated_at = utcnow()


def _sync_hints(db: Session, challenge: Challenge, loaded) -> int:
    existing_by_sequence = {hint.sequence: hint for hint in challenge.hints}
    desired_sequences = {hint.sequence for hint in loaded.hints}

    removed_ids = [
        hint.id for sequence, hint in existing_by_sequence.items() if sequence not in desired_sequences
    ]
    if removed_ids:
        db.execute(delete(HintUnlock).where(HintUnlock.hint_id.in_(removed_ids)))
        for sequence in list(existing_by_sequence):
            if sequence not in desired_sequences:
                db.delete(existing_by_sequence.pop(sequence))

    for hint_in in loaded.hints:
        existing = existing_by_sequence.get(hint_in.sequence)
        if existing is None:
            db.add(Hint(challenge=challenge, sequence=hint_in.sequence, text=hint_in.text))
        else:
            existing.text = hint_in.text
    db.flush()
    return len(loaded.hints)


def _sync_files(db: Session, challenge: Challenge, loaded) -> int:
    for old_file in list(challenge.files):
        db.delete(old_file)
    db.flush()
    for file_in in loaded.files:
        db.add(
            ChallengeFile(
                challenge=challenge,
                display_name=file_in.display_name,
                storage_path=file_in.storage_path,
                content_type=file_in.content_type,
                size_bytes=file_in.size_bytes,
                sha256=file_in.sha256,
            )
        )
    db.flush()
    return len(loaded.files)


def seed_catalog(
    db: Session,
    challenge_root: Path,
    platform: PlatformConfig,
    pepper: str,
    *,
    allow_incomplete: bool = False,
    deactivate_missing: bool | None = None,
    categories: set[str] | None = None,
) -> SeedReport:
    result, errors = validate_catalog(
        challenge_root,
        platform,
        allow_incomplete=allow_incomplete,
        categories=categories,
    )
    if errors:
        raise CatalogValidationError(errors)

    if deactivate_missing is None:
        deactivate_missing = not allow_incomplete

    report = SeedReport(total_challenges=len(result.challenges))
    loaded_ids: set[str] = set()

    try:
        for loaded in result.challenges:
            loaded_ids.add(loaded.id)
            slug_owner = db.scalar(select(Challenge).where(Challenge.slug == loaded.slug))
            if slug_owner is not None and slug_owner.id != loaded.id:
                raise CatalogValidationError(
                    [f"Slug {loaded.slug!r} sudah dipakai oleh challenge {slug_owner.id}."]
                )

            challenge = db.get(Challenge, loaded.id)
            is_new = challenge is None
            if challenge is None:
                challenge = Challenge(
                    id=loaded.id,
                    slug=loaded.slug,
                    name=loaded.name,
                    category=loaded.category,
                    difficulty=loaded.difficulty,
                    points=loaded.points,
                    description=loaded.description,
                    scenario=loaded.scenario,
                    objectives=loaded.objectives,
                    topics=loaded.topics,
                    tools=loaded.tools,
                    learning_objectives=loaded.learning_objectives,
                    tags=loaded.tags,
                    flag_hmac=hash_flag(loaded.flag, pepper),
                    writeup_md=loaded.writeup_md,
                    author=loaded.author,
                    version=loaded.version,
                    created_at=utcnow(),
                )
                db.add(challenge)
                db.flush()
            else:
                db.refresh(challenge, attribute_names=["hints", "files"])

            _apply_challenge_fields(
                challenge,
                loaded,
                platform.difficulty_points(loaded.difficulty),
                hash_flag(loaded.flag, pepper),
            )
            report.total_hints += _sync_hints(db, challenge, loaded)
            report.total_files += _sync_files(db, challenge, loaded)

            if is_new:
                report.created.append(loaded.id)
            else:
                report.updated.append(loaded.id)

        if deactivate_missing:
            others = db.scalars(
                select(Challenge).where(Challenge.is_active.is_(True)).execution_options(
                    populate_existing=True
                )
            ).all()
            for challenge in others:
                if challenge.id in loaded_ids:
                    continue
                if categories is not None and challenge.category not in categories:
                    continue
                challenge.is_active = False
                challenge.updated_at = utcnow()
                report.deactivated.append(challenge.id)

        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise CatalogValidationError([f"Seed gagal karena konflik database: {exc.orig}"]) from exc
    except Exception:
        db.rollback()
        raise

    return report
