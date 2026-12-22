from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_optional_user, get_platform
from app.models import User
from app.schemas.progress import ScoreboardResponse
from app.services import scoreboard_service
from app.services.platform_config import PlatformConfig

router = APIRouter(tags=["scoreboard"])


@router.get("/scoreboard", response_model=ScoreboardResponse)
def scoreboard(
    db: Session = Depends(get_db),
    platform: PlatformConfig = Depends(get_platform),
    user: User | None = Depends(get_optional_user),
) -> dict:
    return scoreboard_service.get_scoreboard(db, platform, user)
