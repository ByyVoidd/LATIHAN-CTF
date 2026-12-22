import re
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import (
    generate_session_token,
    hash_password,
    hash_session_token,
    utcnow,
    verify_password,
)
from app.models import AuthSession, User

USERNAME_CHARS = re.compile(r"^[a-z0-9_.-]+$")


def user_to_dict(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "created_at": user.created_at.isoformat() + "Z",
    }


def _normalize_username(username: str) -> str:
    return username.strip().lower()


def _validate_username(username: str, limits) -> None:
    if (
        len(username) < limits.username_min_length
        or len(username) > limits.username_max_length
        or not USERNAME_CHARS.fullmatch(username)
    ):
        raise AppError(
            422,
            "INVALID_USERNAME",
            f"Username harus {limits.username_min_length}-{limits.username_max_length} karakter "
            "dan hanya memakai huruf kecil, angka, titik, garis bawah, atau tanda hubung.",
        )


def _validate_password(password: str, limits) -> None:
    if len(password) < limits.password_min_length:
        raise AppError(
            422,
            "WEAK_PASSWORD",
            f"Password minimal {limits.password_min_length} karakter.",
        )
    if len(password) > 128:
        raise AppError(422, "INVALID_PASSWORD", "Password terlalu panjang.")


def _create_session(db: Session, user: User, settings: Settings) -> str:
    token = generate_session_token()
    now = utcnow()
    db.add(
        AuthSession(
            token_hash=hash_session_token(token, settings.session_secret),
            user_id=user.id,
            created_at=now,
            expires_at=now + timedelta(hours=settings.session_ttl_hours),
        )
    )
    return token


def register_user(db: Session, settings: Settings, platform, username: str, password: str) -> tuple[User, str]:
    if not settings.allow_registration:
        raise AppError(403, "REGISTRATION_DISABLED", "Pendaftaran akun dinonaktifkan.")

    normalized = _normalize_username(username)
    _validate_username(normalized, platform.limits)
    _validate_password(password, platform.limits)

    existing = db.scalar(select(User).where(User.username == normalized))
    if existing is not None:
        raise AppError(409, "USERNAME_TAKEN", "Username sudah dipakai.")

    user = User(
        username=normalized,
        display_name=normalized,
        password_hash=hash_password(password),
        created_at=utcnow(),
    )
    db.add(user)
    try:
        db.flush()
        token = _create_session(db, user, settings)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(409, "USERNAME_TAKEN", "Username sudah dipakai.") from exc
    db.refresh(user)
    return user, token


def login_user(db: Session, settings: Settings, platform, username: str, password: str) -> tuple[User, str]:
    normalized = _normalize_username(username)
    user = db.scalar(select(User).where(User.username == normalized))
    if user is None or not verify_password(password, user.password_hash):
        raise AppError(401, "INVALID_CREDENTIALS", "Username atau password salah.")

    token = _create_session(db, user, settings)
    db.commit()
    return user, token


def logout_session(db: Session, settings: Settings, raw_token: str | None) -> None:
    if not raw_token:
        return
    token_hash = hash_session_token(raw_token, settings.session_secret)
    db.execute(
        update(AuthSession)
        .where(AuthSession.token_hash == token_hash, AuthSession.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    db.commit()


def get_user_from_token(db: Session, settings: Settings, raw_token: str | None) -> User | None:
    if not raw_token:
        return None
    token_hash = hash_session_token(raw_token, settings.session_secret)
    session = db.get(AuthSession, token_hash)
    now = utcnow()
    if session is None or session.revoked_at is not None or session.expires_at <= now:
        return None
    return db.get(User, session.user_id)
