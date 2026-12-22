from collections.abc import Iterator

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.models import User
from app.services.auth_service import get_user_from_token
from app.services.platform_config import PlatformConfig


def get_db(request: Request) -> Iterator[Session]:
    yield from request.app.state.db.sessions()


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_platform(request: Request) -> PlatformConfig:
    return request.app.state.platform


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> User | None:
    token = request.cookies.get(settings.session_cookie_name)
    return get_user_from_token(db, settings, token)


def get_current_user(user: User | None = Depends(get_optional_user)) -> User:
    if user is None:
        raise AppError(401, "AUTH_REQUIRED", "Login diperlukan untuk mengakses fitur ini.")
    return user
