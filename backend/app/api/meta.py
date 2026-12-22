from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_db, get_platform
from app.core.config import Settings
from app.models import Challenge
from app.schemas.challenge import (
    CategoryMeta,
    DifficultyMeta,
    HealthResponse,
    LimitsMeta,
    MetaResponse,
)
from app.services.platform_config import PlatformConfig

router = APIRouter(tags=["meta"])


@router.get("/meta", response_model=MetaResponse)
def get_meta(
    settings: Settings = Depends(get_app_settings),
    platform: PlatformConfig = Depends(get_platform),
) -> dict:
    categories = [
        CategoryMeta(
            key=category.key,
            label=category.label,
            description=category.description,
            order=category.order,
            id_prefix=category.id_prefix,
        ).model_dump()
        for category in platform.sorted_categories
    ]
    difficulties = [
        DifficultyMeta(
            key=key,
            label=platform.difficulties[key].label,
            points=platform.difficulties[key].points,
            per_category=platform.difficulties[key].per_category,
            order=index,
        ).model_dump()
        for index, key in enumerate(platform.difficulty_order, start=1)
    ]
    limits = platform.limits
    return {
        "app_name": settings.app_name,
        "categories": categories,
        "difficulties": difficulties,
        "limits": LimitsMeta(
            flag_max_length=limits.flag_max_length,
            username_min_length=limits.username_min_length,
            username_max_length=limits.username_max_length,
            password_min_length=limits.password_min_length,
            page_size_default=limits.page_size_default,
            page_size_max=limits.page_size_max,
        ).model_dump(),
        "max_points": platform.max_points,
        "registration_enabled": settings.allow_registration,
    }


@router.get("/health", response_model=HealthResponse)
def health(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> dict:
    active = db.scalar(
        select(func.count()).select_from(Challenge).where(Challenge.is_active.is_(True))
    )
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.app_env,
        "challenges_active": int(active or 0),
        "database": "ok" if db is not None else "unavailable",
    }
