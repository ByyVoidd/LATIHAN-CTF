from pathlib import Path, PurePosixPath

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.models import Challenge, ChallengeFile


def get_challenge_file(
    db: Session, settings: Settings, challenge_id: str, file_id: int
) -> tuple[Path, ChallengeFile, Challenge]:
    challenge = db.scalar(
        select(Challenge).where(Challenge.id == challenge_id, Challenge.is_active.is_(True))
    )
    if challenge is None:
        raise AppError(404, "CHALLENGE_NOT_FOUND", "Challenge tidak ditemukan atau tidak aktif.")

    challenge_file = db.get(ChallengeFile, file_id)
    if challenge_file is None or challenge_file.challenge_id != challenge.id:
        raise AppError(404, "FILE_NOT_FOUND", "File tidak ditemukan untuk challenge ini.")

    raw = challenge_file.storage_path
    if not raw or "\\" in raw or "\x00" in raw:
        raise AppError(404, "FILE_NOT_FOUND", "File tidak ditemukan untuk challenge ini.")

    pure = PurePosixPath(raw)
    if pure.is_absolute() or ".." in pure.parts or len(pure.parts) < 2 or pure.parts[0] != "public":
        raise AppError(404, "FILE_NOT_FOUND", "File tidak ditemukan untuk challenge ini.")

    public_dir = (
        settings.resolved_challenge_root
        / challenge.category
        / challenge.difficulty
        / challenge.slug
        / "public"
    )
    if not public_dir.exists() or public_dir.is_symlink() or public_dir.resolve() != public_dir:
        raise AppError(404, "FILE_NOT_FOUND", "File tidak ditemukan untuk challenge ini.")

    current = public_dir
    for part in pure.parts[1:]:
        current = current / part
        if current.is_symlink():
            raise AppError(404, "FILE_NOT_FOUND", "File tidak ditemukan untuk challenge ini.")

    target = current.resolve()
    try:
        target.relative_to(public_dir.resolve())
    except ValueError as exc:
        raise AppError(404, "FILE_NOT_FOUND", "File tidak ditemukan untuk challenge ini.") from exc
    if not target.is_file():
        raise AppError(404, "FILE_NOT_FOUND", "File tidak ditemukan untuk challenge ini.")

    return target, challenge_file, challenge
