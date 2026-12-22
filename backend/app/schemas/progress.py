from typing import Any

from pydantic import BaseModel


class CategoryProgressOut(BaseModel):
    key: str
    label: str
    solved: int
    total: int
    points_earned: int
    points_max: int
    percent: float


class ActivityOut(BaseModel):
    id: int
    type: str
    challenge_id: str
    challenge_name: str
    category: str
    difficulty: str
    metadata: dict[str, Any] | None
    created_at: str


class DashboardResponse(BaseModel):
    total_challenges: int
    solved_challenges: int
    unsolved_challenges: int
    total_score: int
    max_points: int
    progress: list[CategoryProgressOut]
    recent_activity: list[ActivityOut]


class ActivityListResponse(BaseModel):
    items: list[ActivityOut]
    total: int
    page: int
    limit: int
    pages: int


class CategoryScoreOut(BaseModel):
    key: str
    label: str
    solved: int
    total: int
    points: int
    points_max: int


class ScoreboardEntryOut(BaseModel):
    rank: int
    username: str
    display_name: str
    score: int
    solved_count: int
    last_solved_at: str | None
    category_scores: list[CategoryScoreOut]
    is_current_user: bool


class ScoreboardResponse(BaseModel):
    entries: list[ScoreboardEntryOut]
    current_user: ScoreboardEntryOut | None
    total_participants: int
    max_points: int
