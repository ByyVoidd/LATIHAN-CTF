from typing import Any, Literal

from pydantic import BaseModel, Field


class FileOut(BaseModel):
    id: int
    display_name: str
    content_type: str
    size_bytes: int
    sha256: str


class UnlockedHintOut(BaseModel):
    id: int
    sequence: int
    text: str


class NextHintOut(BaseModel):
    id: int
    sequence: int


class LabOut(BaseModel):
    type: str
    target: str


class ChallengeSummaryOut(BaseModel):
    id: str
    name: str
    category: str
    difficulty: str
    points: int
    summary: str
    solved: bool
    hint_count: int
    file_count: int
    has_lab: bool
    tags: list[str]


class ChallengeListResponse(BaseModel):
    items: list[ChallengeSummaryOut]
    total: int
    page: int
    limit: int
    pages: int


class ChallengeDetailOut(BaseModel):
    id: str
    name: str
    category: str
    difficulty: str
    points: int
    author: str
    version: int
    description: str
    scenario: str
    objectives: list[str]
    topics: list[str]
    tools: list[str]
    learning_objectives: list[str]
    tags: list[str]
    solved: bool
    review_available: bool
    hint_count: int
    unlocked_hints: list[UnlockedHintOut]
    next_hint: NextHintOut | None
    files: list[FileOut]
    lab: LabOut | None


class HintUnlockResponse(BaseModel):
    hint: UnlockedHintOut
    next_hint: NextHintOut | None


class SubmitRequest(BaseModel):
    flag: str = Field(min_length=1, max_length=200)


class SubmitResponse(BaseModel):
    status: Literal["correct", "incorrect", "already_solved"]
    points_awarded: int
    total_score: int
    solved_count: int
    challenge_id: str


class ReviewResponse(BaseModel):
    challenge_id: str
    writeup_md: str
    learning_objectives: list[str]


class CategoryMeta(BaseModel):
    key: str
    label: str
    description: str
    order: int
    id_prefix: str


class DifficultyMeta(BaseModel):
    key: str
    label: str
    points: int
    per_category: int
    order: int


class LimitsMeta(BaseModel):
    flag_max_length: int
    username_min_length: int
    username_max_length: int
    password_min_length: int
    page_size_default: int
    page_size_max: int


class MetaResponse(BaseModel):
    app_name: str
    categories: list[CategoryMeta]
    difficulties: list[DifficultyMeta]
    limits: LimitsMeta
    max_points: int
    registration_enabled: bool


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str
    challenges_active: int
    database: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail
