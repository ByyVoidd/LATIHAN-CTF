from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, get_platform
from app.models import User
from app.schemas.progress import ActivityListResponse, DashboardResponse
from app.services import progress_service
from app.services.platform_config import PlatformConfig

router = APIRouter(tags=["progress"])


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(
    db: Session = Depends(get_db),
    platform: PlatformConfig = Depends(get_platform),
    user: User = Depends(get_current_user),
) -> dict:
    return progress_service.get_dashboard(db, platform, user)


@router.get("/activity", response_model=ActivityListResponse)
def activity(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1),
    db: Session = Depends(get_db),
    platform: PlatformConfig = Depends(get_platform),
    user: User = Depends(get_current_user),
) -> dict:
    return progress_service.list_activity(db, platform, user, page=page, limit=limit)
