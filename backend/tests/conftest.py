from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.session import Database
from app.factory import create_app
from app.services.platform_config import load_platform_config
from app.services.seed_service import seed_catalog

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "challenges"
FIXTURE_FLAG = "LKS{fixture_only_base64_demo}"
DEFAULT_PASSWORD = "password12345"


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    db_path = (tmp_path / "test.db").as_posix()
    return Settings(
        _env_file=None,
        app_env="test",
        app_name="LKS CTF Training Lab 2027",
        database_url=f"sqlite:///{db_path}",
        session_secret="test-session-secret-0123456789abcdef0123456789abcdef",
        flag_pepper="test-flag-pepper-0123456789abcdef0123456789abcdef",
        frontend_origin="http://testserver",
        allow_registration=True,
        session_ttl_hours=24,
        submission_rate_limit=3,
        submission_rate_window_seconds=60,
        challenge_root=str(FIXTURE_ROOT),
    )


@pytest.fixture
def app(settings: Settings) -> Iterator[FastAPI]:
    database = Database(settings.sqlalchemy_database_url)
    database.create_all()
    platform = load_platform_config()
    with database.session() as db:
        seed_catalog(
            db,
            FIXTURE_ROOT,
            platform,
            settings.flag_pepper,
            allow_incomplete=True,
        )

    application = create_app(settings=settings, database=database)
    yield application
    database.dispose()


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def register_user(client: TestClient) -> Callable[..., dict]:
    def _register(username: str = "alice", password: str = DEFAULT_PASSWORD) -> dict:
        response = client.post(
            "/api/auth/register",
            json={"username": username, "password": password},
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _register
