import math
import re
from datetime import timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import is_valid_flag_format, utcnow, verify_flag
from app.models import Activity, Attempt, Challenge, Hint, HintUnlock, Solve, User
from app.services.platform_config import PlatformConfig

VALID_SORTS = {"default", "points_asc", "points_desc", "name"}


def _get_active_challenge(db: Session, challenge_id: str) -> Challenge:
    challenge = db.scalar(
        select(Challenge)
        .where(Challenge.id == challenge_id, Challenge.is_active.is_(True))
        .options(selectinload(Challenge.hints), selectinload(Challenge.files))
    )
    if challenge is None:
        raise AppError(404, "CHALLENGE_NOT_FOUND", "Challenge tidak ditemukan atau tidak aktif.")
    return challenge


def _summary_text(description: str, limit: int = 180) -> str:
    text = re.sub(r"\s+", " ", description).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _file_to_dict(file) -> dict[str, Any]:
    return {
        "id": file.id,
        "display_name": file.display_name,
        "content_type": file.content_type,
        "size_bytes": file.size_bytes,
        "sha256": file.sha256,
    }


def _score_stats(db: Session, user_id: int) -> tuple[int, int]:
    joined = Solve.user_id == user_id
    total_score = db.scalar(
        select(func.coalesce(func.sum(Solve.points_awarded), 0))
        .join(Challenge, Challenge.id == Solve.challenge_id)
        .where(joined, Challenge.is_active.is_(True))
    )
    solved_count = db.scalar(
        select(func.count())
        .select_from(Solve)
        .join(Challenge, Challenge.id == Solve.challenge_id)
        .where(joined, Challenge.is_active.is_(True))
    )
    return int(total_score or 0), int(solved_count or 0)


def list_challenges(
    db: Session,
    platform: PlatformConfig,
    user: User | None,
    *,
    category: str | None,
    difficulty: str | None,
    status: str | None,
    q: str | None,
    page: int,
    limit: int,
    sort: str = "default",
) -> dict[str, Any]:
    if category is not None and category not in platform.category_map:
        raise AppError(422, "INVALID_CATEGORY", "Kategori tidak dikenal.")
    if difficulty is not None and difficulty not in platform.difficulties:
        raise AppError(422, "INVALID_DIFFICULTY", "Difficulty tidak dikenal.")
    if status is not None and status not in {"solved", "unsolved"}:
        raise AppError(422, "INVALID_STATUS", "Status harus solved atau unsolved.")
    if sort not in VALID_SORTS:
        raise AppError(422, "INVALID_SORT", "Nilai sort tidak dikenal.")
    if page < 1:
        raise AppError(422, "INVALID_PAGE", "Halaman minimal 1.")
    if limit < 1 or limit > platform.limits.page_size_max:
        raise AppError(
            422,
            "INVALID_LIMIT",
            f"Limit harus 1-{platform.limits.page_size_max}.",
        )

    solved_ids: set[str] = set()
    if user is not None:
        solved_ids = set(db.scalars(select(Solve.challenge_id).where(Solve.user_id == user.id)).all())

    challenges = db.scalars(
        select(Challenge)
        .where(Challenge.is_active.is_(True))
        .options(selectinload(Challenge.hints), selectinload(Challenge.files))
    ).all()

    query = (q or "").strip().lower()
    category_order = {c.key: c.order for c in platform.categories}
    difficulty_order = {key: index for index, key in enumerate(platform.difficulty_order)}

    filtered: list[Challenge] = []
    for challenge in challenges:
        if category and challenge.category != category:
            continue
        if difficulty and challenge.difficulty != difficulty:
            continue
        is_solved = challenge.id in solved_ids
        if status == "solved" and not is_solved:
            continue
        if status == "unsolved" and is_solved:
            continue
        if query:
            haystack = " ".join(
                [
                    challenge.id,
                    challenge.name,
                    challenge.description,
                    challenge.scenario,
                    " ".join(challenge.tags or []),
                    " ".join(challenge.topics or []),
                ]
            ).lower()
            if query not in haystack:
                continue
        filtered.append(challenge)

    if sort == "points_asc":
        filtered.sort(key=lambda c: (c.points, c.id))
    elif sort == "points_desc":
        filtered.sort(key=lambda c: (-c.points, c.id))
    elif sort == "name":
        filtered.sort(key=lambda c: (c.name.lower(), c.id))
    else:
        filtered.sort(
            key=lambda c: (
                category_order.get(c.category, 999),
                difficulty_order.get(c.difficulty, 999),
                c.id,
            )
        )

    total = len(filtered)
    pages = math.ceil(total / limit) if total else 0
    start = (page - 1) * limit
    page_items = filtered[start : start + limit]

    items = [
        {
            "id": challenge.id,
            "name": challenge.name,
            "category": challenge.category,
            "difficulty": challenge.difficulty,
            "points": challenge.points,
            "summary": _summary_text(challenge.description),
            "solved": challenge.id in solved_ids,
            "hint_count": len(challenge.hints),
            "file_count": len(challenge.files),
            "has_lab": challenge.lab_json is not None,
            "tags": list(challenge.tags or []),
        }
        for challenge in page_items
    ]
    return {"items": items, "total": total, "page": page, "limit": limit, "pages": pages}


def get_challenge_detail(
    db: Session,
    challenge_id: str,
    user: User | None,
) -> dict[str, Any]:
    challenge = _get_active_challenge(db, challenge_id)
    solved = False
    unlocked_hints: list[Hint] = []
    if user is not None:
        solved = db.get(Solve, (user.id, challenge.id)) is not None
        unlocked_hints = list(
            db.scalars(
                select(Hint)
                .join(HintUnlock, HintUnlock.hint_id == Hint.id)
                .where(Hint.challenge_id == challenge.id, HintUnlock.user_id == user.id)
                .order_by(Hint.sequence)
            ).all()
        )
    unlocked_ids = {hint.id for hint in unlocked_hints}
    next_hint = None
    if user is not None:
        for hint in challenge.hints:
            if hint.id not in unlocked_ids:
                next_hint = {"id": hint.id, "sequence": hint.sequence}
                break

    lab = None
    if isinstance(challenge.lab_json, dict) and challenge.lab_json.get("type") == "service":
        lab = {"type": "service", "target": challenge.lab_json.get("target", "")}

    return {
        "id": challenge.id,
        "name": challenge.name,
        "category": challenge.category,
        "difficulty": challenge.difficulty,
        "points": challenge.points,
        "author": challenge.author,
        "version": challenge.version,
        "description": challenge.description,
        "scenario": challenge.scenario,
        "objectives": list(challenge.objectives or []),
        "topics": list(challenge.topics or []),
        "tools": list(challenge.tools or []),
        "learning_objectives": list(challenge.learning_objectives or []),
        "tags": list(challenge.tags or []),
        "solved": solved,
        "review_available": solved,
        "hint_count": len(challenge.hints),
        "unlocked_hints": [
            {"id": hint.id, "sequence": hint.sequence, "text": hint.text}
            for hint in unlocked_hints
        ],
        "next_hint": next_hint,
        "files": [_file_to_dict(file) for file in challenge.files],
        "lab": lab,
    }


def unlock_hint(db: Session, challenge_id: str, hint_id: int, user: User) -> dict[str, Any]:
    challenge = _get_active_challenge(db, challenge_id)
    hint = next((item for item in challenge.hints if item.id == hint_id), None)
    if hint is None:
        raise AppError(404, "HINT_NOT_FOUND", "Hint tidak ditemukan untuk challenge ini.")

    existing = db.get(HintUnlock, (user.id, hint.id))
    if existing is None:
        unlocked_count = db.scalar(
            select(func.count())
            .select_from(HintUnlock)
            .join(Hint, Hint.id == HintUnlock.hint_id)
            .where(Hint.challenge_id == challenge.id, HintUnlock.user_id == user.id)
        )
        if hint.sequence != int(unlocked_count or 0) + 1:
            raise AppError(
                409,
                "HINT_LOCKED",
                "Hint harus dibuka secara berurutan. Buka hint sebelumnya terlebih dahulu.",
            )
        db.add(HintUnlock(user_id=user.id, hint_id=hint.id, unlocked_at=utcnow()))
        db.add(
            Activity(
                user_id=user.id,
                type="hint_unlocked",
                challenge_id=challenge.id,
                metadata_json={"sequence": hint.sequence},
                created_at=utcnow(),
            )
        )
        try:
            db.commit()
        except IntegrityError:
            db.rollback()

    next_hint = next(
        (item for item in challenge.hints if item.sequence == hint.sequence + 1),
        None,
    )
    return {
        "hint": {"id": hint.id, "sequence": hint.sequence, "text": hint.text},
        "next_hint": (
            {"id": next_hint.id, "sequence": next_hint.sequence} if next_hint else None
        ),
    }


def submit_flag(
    db: Session,
    settings: Settings,
    platform: PlatformConfig,
    challenge_id: str,
    user: User,
    candidate: str,
) -> dict[str, Any]:
    challenge = _get_active_challenge(db, challenge_id)

    if db.get(Solve, (user.id, challenge.id)) is not None:
        total_score, solved_count = _score_stats(db, user.id)
        return {
            "status": "already_solved",
            "points_awarded": 0,
            "total_score": total_score,
            "solved_count": solved_count,
            "challenge_id": challenge.id,
        }

    now = utcnow()
    window_start = now - timedelta(seconds=settings.submission_rate_window_seconds)
    attempts_in_window = db.scalar(
        select(func.count())
        .select_from(Attempt)
        .where(Attempt.user_id == user.id, Attempt.created_at >= window_start)
    )
    if int(attempts_in_window or 0) >= settings.submission_rate_limit:
        oldest = db.scalar(
            select(func.min(Attempt.created_at)).where(
                Attempt.user_id == user.id, Attempt.created_at >= window_start
            )
        )
        retry_after = 1
        if oldest is not None:
            elapsed = (now - oldest).total_seconds()
            retry_after = max(1, math.ceil(settings.submission_rate_window_seconds - elapsed))
        raise AppError(
            429,
            "RATE_LIMITED",
            "Terlalu banyak percobaan submit. Coba lagi nanti.",
            headers={"Retry-After": str(retry_after)},
        )

    normalized = candidate.strip()
    if len(normalized) > platform.limits.flag_max_length:
        raise AppError(
            422,
            "FLAG_TOO_LONG",
            f"Flag maksimal {platform.limits.flag_max_length} karakter.",
        )

    is_correct = is_valid_flag_format(normalized) and verify_flag(
        normalized, challenge.flag_hmac, settings.flag_pepper
    )

    db.add(Attempt(user_id=user.id, challenge_id=challenge.id, is_correct=is_correct, created_at=now))

    if not is_correct:
        db.commit()
        total_score, solved_count = _score_stats(db, user.id)
        return {
            "status": "incorrect",
            "points_awarded": 0,
            "total_score": total_score,
            "solved_count": solved_count,
            "challenge_id": challenge.id,
        }

    db.add(
        Solve(
            user_id=user.id,
            challenge_id=challenge.id,
            points_awarded=challenge.points,
            solved_at=now,
        )
    )
    db.add(
        Activity(
            user_id=user.id,
            type="solved",
            challenge_id=challenge.id,
            metadata_json={"points": challenge.points},
            created_at=now,
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        total_score, solved_count = _score_stats(db, user.id)
        return {
            "status": "already_solved",
            "points_awarded": 0,
            "total_score": total_score,
            "solved_count": solved_count,
            "challenge_id": challenge.id,
        }

    total_score, solved_count = _score_stats(db, user.id)
    return {
        "status": "correct",
        "points_awarded": challenge.points,
        "total_score": total_score,
        "solved_count": solved_count,
        "challenge_id": challenge.id,
    }


def get_review(db: Session, challenge_id: str, user: User) -> dict[str, Any]:
    challenge = _get_active_challenge(db, challenge_id)
    if db.get(Solve, (user.id, challenge.id)) is None:
        raise AppError(
            403,
            "REVIEW_LOCKED",
            "Pembahasan hanya tersedia setelah challenge diselesaikan.",
        )
    return {
        "challenge_id": challenge.id,
        "writeup_md": challenge.writeup_md,
        "learning_objectives": list(challenge.learning_objectives or []),
    }
