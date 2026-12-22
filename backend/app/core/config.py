from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Central runtime configuration loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "production", "test"] = "development"
    app_name: str = "LKS CTF Training Lab 2027"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    frontend_origin: str = "http://127.0.0.1:5173"
    allow_registration: bool = True

    database_url: str = "sqlite:///./data/ctf.db"

    session_secret: str = "CHANGE_ME_generate_with_openssl_rand_hex_32"
    flag_pepper: str = "CHANGE_ME_generate_a_different_openssl_rand_hex_32"

    session_ttl_hours: int = 24
    submission_rate_limit: int = 10
    submission_rate_window_seconds: int = 60

    challenge_root: str = "challenges"
    lab_bind_host: str = "127.0.0.1"
    lab_network_name: str = "lks-lab-internal"

    @model_validator(mode="after")
    def validate_secrets(self) -> "Settings":
        if self.app_env == "test":
            return self
        for name, value in (
            ("SESSION_SECRET", self.session_secret),
            ("FLAG_PEPPER", self.flag_pepper),
        ):
            if "CHANGE_ME" in value or len(value) < 32:
                raise ValueError(
                    f"{name} harus diisi dengan nilai acak minimal 32 karakter. "
                    "Salin .env.example menjadi .env lalu ganti nilainya."
                )
        if self.session_secret == self.flag_pepper:
            raise ValueError("SESSION_SECRET dan FLAG_PEPPER harus berbeda.")
        if not self.frontend_origin.startswith(("http://127.0.0.1", "http://localhost", "https://")):
            raise ValueError("FRONTEND_ORIGIN harus berupa origin http://127.0.0.1, http://localhost, atau https.")
        if self.lab_bind_host != "127.0.0.1":
            raise ValueError("LAB_BIND_HOST harus 127.0.0.1. Lab tidak boleh terbuka ke jaringan publik.")
        return self

    @property
    def sqlalchemy_database_url(self) -> str:
        url = self.database_url
        prefix = "sqlite:///"
        if url.startswith(prefix) and not url.startswith("sqlite:////") and ":memory:" not in url:
            raw_path = url[len(prefix) :]
            path = Path(raw_path)
            if not path.is_absolute():
                path = (PROJECT_ROOT / path).resolve()
            path.parent.mkdir(parents=True, exist_ok=True)
            return f"{prefix}{path.as_posix()}"
        return url

    @property
    def resolved_challenge_root(self) -> Path:
        path = Path(self.challenge_root)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        return path.resolve()

    @property
    def resolved_data_dir(self) -> Path:
        path = PROJECT_ROOT / "data"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def session_cookie_name(self) -> str:
        return "lks_session"

    @property
    def cookie_secure(self) -> bool:
        return self.frontend_origin.startswith("https://")


@lru_cache
def get_settings() -> Settings:
    return Settings()
