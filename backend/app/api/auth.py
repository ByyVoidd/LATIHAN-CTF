from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_db, get_optional_user, get_platform
from app.core.config import Settings
from app.schemas.auth import LoginRequest, MessageResponse, RegisterRequest, UserOut
from app.services.auth_service import (
    login_user,
    logout_session,
    register_user,
    user_to_dict,
)
from app.services.platform_config import PlatformConfig

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    platform: PlatformConfig = Depends(get_platform),
) -> dict:
    user, token = register_user(db, settings, platform, payload.username, payload.password)
    _set_session_cookie(response, token, settings)
    return user_to_dict(user)


@router.post("/login", response_model=UserOut)
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    platform: PlatformConfig = Depends(get_platform),
) -> dict:
    user, token = login_user(db, settings, platform, payload.username, payload.password)
    _set_session_cookie(response, token, settings)
    return user_to_dict(user)


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> dict:
    token = request.cookies.get(settings.session_cookie_name)
    logout_session(db, settings, token)
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    return {"message": "Logout berhasil."}


@router.get("/me", response_model=UserOut | None)
def me(user=Depends(get_optional_user)) -> dict | None:
    return user_to_dict(user) if user is not None else None
