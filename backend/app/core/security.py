import hashlib
import hmac
import re
import secrets
from datetime import datetime, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

FLAG_PATTERN = re.compile(r"^LKS\{[A-Za-z0-9_\-:.@+]{4,80}\}$")
USERNAME_PATTERN = re.compile(r"^[a-z0-9_.-]{3,32}$")
SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

_password_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16,
)


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str, session_secret: str) -> str:
    return hmac.new(
        session_secret.encode("utf-8"),
        token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def hash_flag(flag: str, pepper: str) -> str:
    return hmac.new(
        pepper.encode("utf-8"),
        flag.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_flag(candidate: str, stored_hmac: str, pepper: str) -> bool:
    candidate_hmac = hash_flag(candidate, pepper)
    return hmac.compare_digest(candidate_hmac, stored_hmac)


def is_valid_flag_format(flag: str) -> bool:
    return bool(FLAG_PATTERN.fullmatch(flag))


def utcnow() -> datetime:
    """Naive UTC timestamp, stored consistently in SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
