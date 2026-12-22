from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import (
    get_app_settings,
    get_current_user,
    get_db,
    get_optional_user,
    get_platform,
)
from app.core.config import Settings
from app.models import User
from app.schemas.challenge import (
    ChallengeDetailOut,
    ChallengeListResponse,
    HintUnlockResponse,
    ReviewResponse,
    SubmitRequest,
    SubmitResponse,
)
from app.services import challenge_service, file_service
from app.services.platform_config import PlatformConfig

router = APIRouter(prefix="/challenges", tags=["challenges"])


@router.get("", response_model=ChallengeListResponse)
def list_challenges(
    category: str | None = Query(default=None, max_length=32),
    difficulty: str | None = Query(default=None, max_length=16),
    status: str | None = Query(default=None, max_length=16),
    q: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    limit: int | None = Query(default=None, ge=1),
    sort: str = Query(default="default", max_length=20),
    db: Session = Depends(get_db),
    platform: PlatformConfig = Depends(get_platform),
    user: User | None = Depends(get_optional_user),
) -> dict:
    return challenge_service.list_challenges(
        db,
        platform,
        user,
        category=category,
        difficulty=difficulty,
        status=status,
        q=q,
        page=page,
        limit=limit if limit is not None else platform.limits.page_size_default,
        sort=sort,
    )


@router.get("/{challenge_id}", response_model=ChallengeDetailOut)
def get_challenge(
    challenge_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> dict:
    return challenge_service.get_challenge_detail(db, challenge_id, user)


@router.get("/{challenge_id}/files/{file_id}")
def download_file(
    challenge_id: str,
    file_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
):
    path, challenge_file, _challenge = file_service.get_challenge_file(
        db, settings, challenge_id, file_id
    )
    headers = {
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
    }
    return FileResponse(
        path=path,
        media_type="application/octet-stream",
        filename=challenge_file.display_name,
        headers=headers,
    )


@router.post("/{challenge_id}/hints/{hint_id}/unlock", response_model=HintUnlockResponse)
def unlock_hint(
    challenge_id: str,
    hint_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    return challenge_service.unlock_hint(db, challenge_id, hint_id, user)


@router.post("/{challenge_id}/submit", response_model=SubmitResponse)
def submit_flag(
    challenge_id: str,
    payload: SubmitRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    platform: PlatformConfig = Depends(get_platform),
    user: User = Depends(get_current_user),
) -> dict:
    return challenge_service.submit_flag(
        db, settings, platform, challenge_id, user, payload.flag
    )


@router.get("/{challenge_id}/review", response_model=ReviewResponse)
def get_review(
    challenge_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    return challenge_service.get_review(db, challenge_id, user)
