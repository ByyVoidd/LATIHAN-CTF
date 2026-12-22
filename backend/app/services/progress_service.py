import math
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Activity, Challenge, Solve, User
from app.services.platform_config import PlatformConfig


def _activity_to_dict(activity: Activity, challenge: Challenge) -> dict[str, Any]:
    return {
        "id": activity.id,
        "type": activity.type,
        "challenge_id": activity.challenge_id,
        "challenge_name": challenge.name,
        "category": challenge.category,
        "difficulty": challenge.difficulty,
        "metadata": activity.metadata_json,
        "created_at": activity.created_at.isoformat() + "Z",
    }


def _recent_activity(db: Session, user_id: int, limit: int = 10) -> list[dict[str, Any]]:
    rows = db.execute(
        select(Activity, Challenge)
        .join(Challenge, Challenge.id == Activity.challenge_id)
        .where(Activity.user_id == user_id)
        .order_by(Activity.created_at.desc(), Activity.id.desc())
        .limit(limit)
    ).all()
    return [_activity_to_dict(activity, challenge) for activity, challenge in rows]


def get_dashboard(db: Session, platform: PlatformConfig, user: User) -> dict[str, Any]:
    challenges = list(db.scalars(select(Challenge).where(Challenge.is_active.is_(True))).all())
    active_ids = {challenge.id for challenge in challenges}
    solves = db.execute(
        select(Solve.challenge_id, Solve.points_awarded).where(Solve.user_id == user.id)
    ).all()
    solved_active = {challenge_id: points for challenge_id, points in solves if challenge_id in active_ids}

    by_category: dict[str, list[Challenge]] = {category.key: [] for category in platform.categories}
    for challenge in challenges:
        by_category.setdefault(challenge.category, []).append(challenge)

    progress: list[dict[str, Any]] = []
    for category in platform.sorted_categories:
        items = by_category.get(category.key, [])
        total = len(items)
        solved = sum(1 for item in items if item.id in solved_active)
        points_max = sum(item.points for item in items)
        points_earned = sum(solved_active[item.id] for item in items if item.id in solved_active)
        percent = round((solved / total) * 100, 1) if total else 0.0
        progress.append(
            {
                "key": category.key,
                "label": category.label,
                "solved": solved,
                "total": total,
                "points_earned": points_earned,
                "points_max": points_max,
                "percent": percent,
            }
        )

    total_challenges = len(challenges)
    solved_count = len(solved_active)
    return {
        "total_challenges": total_challenges,
        "solved_challenges": solved_count,
        "unsolved_challenges": total_challenges - solved_count,
        "total_score": sum(solved_active.values()),
        "max_points": sum(item.points for item in challenges),
        "progress": progress,
        "recent_activity": _recent_activity(db, user.id, limit=10),
    }


def list_activity(
    db: Session,
    platform: PlatformConfig,
    user: User,
    *,
    page: int,
    limit: int,
) -> dict[str, Any]:
    if page < 1:
        raise AppError(422, "INVALID_PAGE", "Halaman minimal 1.")
    if limit < 1 or limit > platform.limits.page_size_max:
        raise AppError(422, "INVALID_LIMIT", f"Limit harus 1-{platform.limits.page_size_max}.")

    total = int(
        db.scalar(
            select(func.count()).select_from(Activity).where(Activity.user_id == user.id)
        )
        or 0
    )
    rows = db.execute(
        select(Activity, Challenge)
        .join(Challenge, Challenge.id == Activity.challenge_id)
        .where(Activity.user_id == user.id)
        .order_by(Activity.created_at.desc(), Activity.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()
    pages = math.ceil(total / limit) if total else 0
    return {
        "items": [_activity_to_dict(activity, challenge) for activity, challenge in rows],
        "total": total,
        "page": page,
        "limit": limit,
        "pages": pages,
    }
