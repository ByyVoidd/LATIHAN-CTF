from collections import defaultdict
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Challenge, Solve, User
from app.services.platform_config import PlatformConfig


def _category_totals(platform: PlatformConfig, challenges: list[Challenge]) -> dict[str, tuple[int, int]]:
    totals: dict[str, tuple[int, int]] = {c.key: (0, 0) for c in platform.categories}
    for challenge in challenges:
        count, points = totals.get(challenge.category, (0, 0))
        totals[challenge.category] = (count + 1, points + challenge.points)
    return totals


def _entry_to_dict(
    entry: dict[str, Any],
    rank: int,
    platform: PlatformConfig,
    category_totals: dict[str, tuple[int, int]],
    current_user_id: int | None,
) -> dict[str, Any]:
    last_solved: datetime | None = entry["last_solved_at"]
    category_scores = []
    for category in platform.sorted_categories:
        total, points_max = category_totals.get(category.key, (0, 0))
        solved, points = entry["by_category"].get(category.key, (0, 0))
        category_scores.append(
            {
                "key": category.key,
                "label": category.label,
                "solved": solved,
                "total": total,
                "points": points,
                "points_max": points_max,
            }
        )
    return {
        "rank": rank,
        "username": entry["username"],
        "display_name": entry["display_name"],
        "score": entry["score"],
        "solved_count": entry["solved_count"],
        "last_solved_at": last_solved.isoformat() + "Z" if last_solved else None,
        "category_scores": category_scores,
        "is_current_user": entry["user_id"] == current_user_id,
    }


def get_scoreboard(
    db: Session,
    platform: PlatformConfig,
    current_user: User | None,
) -> dict[str, Any]:
    challenges = list(db.scalars(select(Challenge).where(Challenge.is_active.is_(True))).all())
    active_ids = {challenge.id for challenge in challenges}
    category_totals = _category_totals(platform, challenges)
    max_points = sum(challenge.points for challenge in challenges)

    users = list(db.scalars(select(User)).all())
    entries_by_user: dict[int, dict[str, Any]] = {}
    for user in users:
        entries_by_user[user.id] = {
            "user_id": user.id,
            "username": user.username,
            "display_name": user.display_name,
            "score": 0,
            "solved_count": 0,
            "last_solved_at": None,
            "by_category": defaultdict(lambda: [0, 0]),
        }

    solves = db.execute(
        select(Solve.user_id, Solve.challenge_id, Solve.points_awarded, Solve.solved_at).where(
            Solve.challenge_id.in_(active_ids)
        )
    ).all()
    challenge_category = {challenge.id: challenge.category for challenge in challenges}

    for user_id, challenge_id, points_awarded, solved_at in solves:
        entry = entries_by_user.get(user_id)
        if entry is None:
            continue
        entry["score"] += points_awarded
        entry["solved_count"] += 1
        if entry["last_solved_at"] is None or solved_at > entry["last_solved_at"]:
            entry["last_solved_at"] = solved_at
        category = challenge_category[challenge_id]
        entry["by_category"][category][0] += 1
        entry["by_category"][category][1] += points_awarded

    ranked = sorted(
        entries_by_user.values(),
        key=lambda e: (
            -e["score"],
            e["last_solved_at"] is None,
            e["last_solved_at"] or datetime.min,
            e["username"],
        ),
    )

    limit = platform.limits.scoreboard_limit
    current_user_id = current_user.id if current_user is not None else None
    top_entries = [
        _entry_to_dict(entry, rank, platform, category_totals, current_user_id)
        for rank, entry in enumerate(ranked[:limit], start=1)
    ]

    current_entry = None
    if current_user_id is not None:
        for rank, entry in enumerate(ranked, start=1):
            if entry["user_id"] == current_user_id:
                current_entry = _entry_to_dict(
                    entry, rank, platform, category_totals, current_user_id
                )
                break

    return {
        "entries": top_entries,
        "current_user": current_entry,
        "total_participants": len(users),
        "max_points": max_points,
    }
