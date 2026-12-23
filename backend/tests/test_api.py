from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.core.config import Settings
from app.core.security import utcnow
from app.db.session import Database
from app.factory import create_app
from app.models import Attempt, Challenge, Hint, HintUnlock, Solve, User
from tests.conftest import DEFAULT_PASSWORD, FIXTURE_FLAG, FIXTURE_ROOT

CHALLENGE_ID = "WEB-900"
GOOD_FLAG = FIXTURE_FLAG
WRONG_FLAG = "LKS{this_is_not_the_flag}"


def _register(client: TestClient, username: str = "alice") -> dict:
    response = client.post(
        "/api/auth/register", json={"username": username, "password": DEFAULT_PASSWORD}
    )
    assert response.status_code == 201, response.text
    return response.json()


def _submit(client: TestClient, flag: str):
    return client.post(f"/api/challenges/{CHALLENGE_ID}/submit", json={"flag": flag})


def _detail(client: TestClient) -> dict:
    response = client.get(f"/api/challenges/{CHALLENGE_ID}")
    assert response.status_code == 200, response.text
    return response.json()


def test_meta_exposes_config_and_max_points(client: TestClient) -> None:
    response = client.get("/api/meta")
    assert response.status_code == 200
    data = response.json()
    assert [c["key"] for c in data["categories"]] == [
        "web",
        "forensics",
        "cryptography",
        "reverse-engineering",
        "pwn",
        "osint",
    ]
    assert {d["key"]: d["points"] for d in data["difficulties"]} == {
        "easy": 100,
        "medium": 250,
        "hard": 500,
        "expert": 1000,
    }
    assert data["max_points"] == 31500
    assert data["registration_enabled"] is True


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["challenges_active"] == 1


def test_auth_register_login_logout(client: TestClient) -> None:
    assert client.get("/api/dashboard").status_code == 401
    assert client.get("/api/auth/me").json() is None

    user = _register(client, "Alice")
    assert user["username"] == "alice"

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["username"] == "alice"

    duplicate = client.post(
        "/api/auth/register", json={"username": "ALICE", "password": DEFAULT_PASSWORD}
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "USERNAME_TAKEN"

    weak = client.post("/api/auth/register", json={"username": "bob", "password": "short"})
    assert weak.status_code == 422
    assert weak.json()["error"]["code"] == "WEAK_PASSWORD"

    bad_username = client.post(
        "/api/auth/register", json={"username": "bad name!", "password": DEFAULT_PASSWORD}
    )
    assert bad_username.status_code == 422
    assert bad_username.json()["error"]["code"] == "INVALID_USERNAME"

    logout = client.post("/api/auth/logout")
    assert logout.status_code == 200
    assert client.get("/api/auth/me").json() is None

    wrong = client.post(
        "/api/auth/login", json={"username": "alice", "password": "wrong-password"}
    )
    assert wrong.status_code == 401
    assert wrong.json()["error"]["code"] == "INVALID_CREDENTIALS"

    login = client.post(
        "/api/auth/login", json={"username": "ALICE", "password": DEFAULT_PASSWORD}
    )
    assert login.status_code == 200
    assert login.json()["username"] == "alice"


def test_public_challenge_list_and_detail_do_not_leak_flag_or_writeup(client: TestClient) -> None:
    listing = client.get("/api/challenges")
    assert listing.status_code == 200
    data = listing.json()
    assert data["total"] == 1
    assert data["items"][0]["id"] == CHALLENGE_ID
    assert data["items"][0]["solved"] is False
    assert "flag" not in listing.text.lower().replace("flags", "")
    assert GOOD_FLAG not in listing.text
    assert "writeup" not in listing.text.lower()

    detail = client.get(f"/api/challenges/{CHALLENGE_ID}")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["solved"] is False
    assert payload["review_available"] is False
    assert payload["unlocked_hints"] == []
    assert payload["next_hint"] is None
    assert len(payload["files"]) == 1
    assert GOOD_FLAG not in detail.text
    assert "flag_hmac" not in detail.text
    assert "Pembahasan:" not in detail.text
    assert detail.headers["x-content-type-options"] == "nosniff"
    assert "default-src 'none'" in detail.headers["content-security-policy"]

    review = client.get(f"/api/challenges/{CHALLENGE_ID}/review")
    assert review.status_code == 401


def test_public_challenge_filters_search_and_errors(client: TestClient) -> None:
    assert client.get("/api/challenges", params={"category": "web"}).json()["total"] == 1
    assert client.get("/api/challenges", params={"difficulty": "easy"}).json()["total"] == 1
    assert client.get("/api/challenges", params={"category": "pwn"}).json()["total"] == 0
    assert client.get("/api/challenges", params={"q": "header"}).json()["total"] == 1
    assert client.get("/api/challenges", params={"q": "tidak-ada"}).json()["total"] == 0
    assert client.get("/api/challenges", params={"q": "%"}).json()["total"] == 0

    invalid_category = client.get("/api/challenges", params={"category": "unknown"})
    assert invalid_category.status_code == 422
    assert invalid_category.json()["error"]["code"] == "INVALID_CATEGORY"

    too_many = client.get("/api/challenges", params={"limit": 500})
    assert too_many.status_code == 422
    assert too_many.json()["error"]["code"] == "INVALID_LIMIT"

    missing = client.get("/api/challenges/WEB-999")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "CHALLENGE_NOT_FOUND"


def test_file_download_and_missing_file(client: TestClient) -> None:
    detail = _detail(client)
    file_id = detail["files"][0]["id"]
    download = client.get(f"/api/challenges/{CHALLENGE_ID}/files/{file_id}")
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("application/octet-stream")
    assert "attachment" in download.headers["content-disposition"]
    assert download.headers["x-content-type-options"] == "nosniff"
    assert b"X-Lab-Clue:" in download.content
    assert GOOD_FLAG.encode() not in download.content

    missing = client.get(f"/api/challenges/{CHALLENGE_ID}/files/999999")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "FILE_NOT_FOUND"


def test_hints_unlock_in_order_and_are_idempotent(
    client: TestClient, app: FastAPI, register_user
) -> None:
    register_user("alice")
    detail = _detail(client)
    assert detail["hint_count"] == 2
    assert detail["next_hint"]["sequence"] == 1

    with app.state.db.session() as db:
        hints = db.scalars(
            select(Hint).where(Hint.challenge_id == CHALLENGE_ID).order_by(Hint.sequence)
        ).all()
        hint_ids = {hint.sequence: hint.id for hint in hints}

    skipped = client.post(f"/api/challenges/{CHALLENGE_ID}/hints/{hint_ids[2]}/unlock")
    assert skipped.status_code == 409
    assert skipped.json()["error"]["code"] == "HINT_LOCKED"

    first = client.post(f"/api/challenges/{CHALLENGE_ID}/hints/{hint_ids[1]}/unlock")
    assert first.status_code == 200
    assert first.json()["hint"]["sequence"] == 1
    assert first.json()["next_hint"]["sequence"] == 2

    again = client.post(f"/api/challenges/{CHALLENGE_ID}/hints/{hint_ids[1]}/unlock")
    assert again.status_code == 200

    with app.state.db.session() as db:
        unlock_count = len(
            db.scalars(
                select(HintUnlock).where(HintUnlock.user_id == 1, HintUnlock.hint_id == hint_ids[1])
            ).all()
        )
    assert unlock_count == 1

    second = client.post(f"/api/challenges/{CHALLENGE_ID}/hints/{hint_ids[2]}/unlock")
    assert second.status_code == 200
    assert second.json()["next_hint"] is None

    detail_after = _detail(client)
    assert [hint["sequence"] for hint in detail_after["unlocked_hints"]] == [1, 2]
    assert detail_after["next_hint"] is None


def test_hint_unlock_requires_login_and_valid_hint(client: TestClient, register_user) -> None:
    response = client.post(f"/api/challenges/{CHALLENGE_ID}/hints/1/unlock")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_REQUIRED"

    register_user("alice")
    invalid = client.post(f"/api/challenges/{CHALLENGE_ID}/hints/999999/unlock")
    assert invalid.status_code == 404
    assert invalid.json()["error"]["code"] == "HINT_NOT_FOUND"


def test_submit_flag_correct_duplicate_and_review_gate(
    client: TestClient, app: FastAPI, register_user
) -> None:
    register_user("alice")

    guest = _submit(TestClient(app), GOOD_FLAG)
    assert guest.status_code == 401

    blocked_review = client.get(f"/api/challenges/{CHALLENGE_ID}/review")
    assert blocked_review.status_code == 403
    assert blocked_review.json()["error"]["code"] == "REVIEW_LOCKED"

    wrong = _submit(client, WRONG_FLAG)
    assert wrong.status_code == 200
    assert wrong.json()["status"] == "incorrect"
    assert wrong.json()["points_awarded"] == 0
    assert _detail(client)["solved"] is False

    correct = _submit(client, f"  {GOOD_FLAG}\n")
    assert correct.status_code == 200
    assert correct.json() == {
        "status": "correct",
        "points_awarded": 100,
        "total_score": 100,
        "solved_count": 1,
        "challenge_id": CHALLENGE_ID,
    }

    duplicate = _submit(client, GOOD_FLAG)
    assert duplicate.status_code == 200
    assert duplicate.json()["status"] == "already_solved"
    assert duplicate.json()["points_awarded"] == 0
    assert duplicate.json()["total_score"] == 100

    detail = _detail(client)
    assert detail["solved"] is True
    assert detail["review_available"] is True

    review = client.get(f"/api/challenges/{CHALLENGE_ID}/review")
    assert review.status_code == 200
    assert "Langkah" in review.json()["writeup_md"]
    assert len(review.json()["learning_objectives"]) >= 1
    assert GOOD_FLAG not in review.text

    with app.state.db.session() as db:
        solves = db.scalars(select(Solve).where(Solve.challenge_id == CHALLENGE_ID)).all()
        assert len(solves) == 1
        assert solves[0].points_awarded == 100
        attempts = db.scalars(select(Attempt).where(Attempt.challenge_id == CHALLENGE_ID)).all()
        assert [attempt.is_correct for attempt in attempts] == [False, True]


def test_flag_not_stored_in_plaintext_in_database(client: TestClient, app: FastAPI) -> None:
    with app.state.db.session() as db:
        challenge = db.get(Challenge, CHALLENGE_ID)
        assert challenge is not None
        assert challenge.flag_hmac != GOOD_FLAG
        assert len(challenge.flag_hmac) == 64
        values = [
            challenge.id,
            challenge.slug,
            challenge.name,
            challenge.description,
            challenge.scenario,
            challenge.writeup_md,
            challenge.flag_hmac,
            str(challenge.objectives),
            str(challenge.hints[0].text),
        ]
        assert all(GOOD_FLAG not in value for value in values)


def test_rate_limit_counts_attempts_without_storing_flag(
    client: TestClient, app: FastAPI, register_user
) -> None:
    register_user("alice")
    for index in range(3):
        response = _submit(client, f"LKS{{wrong_attempt_{index}}}")
        assert response.status_code == 200
        assert response.json()["status"] == "incorrect"

    limited = _submit(client, GOOD_FLAG)
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert int(limited.headers["retry-after"]) >= 1

    with app.state.db.session() as db:
        attempts = db.scalars(select(Attempt)).all()
        assert len(attempts) == 3
        row_values = [str(value) for attempt in attempts for value in attempt.__dict__.values()]
        assert all("wrong_attempt" not in value for value in row_values)


def test_cross_user_isolation_and_scoreboard(
    client: TestClient, app: FastAPI, register_user
) -> None:
    register_user("alice")
    assert _submit(client, GOOD_FLAG).json()["status"] == "correct"
    client.post("/api/auth/logout")

    register_user("bob")
    detail = _detail(client)
    assert detail["solved"] is False
    assert detail["unlocked_hints"] == []
    assert client.get(f"/api/challenges/{CHALLENGE_ID}/review").status_code == 403
    assert client.get("/api/dashboard").json()["total_score"] == 0

    scoreboard = client.get("/api/scoreboard")
    assert scoreboard.status_code == 200
    board = scoreboard.json()
    assert board["total_participants"] == 2
    assert [entry["username"] for entry in board["entries"]] == ["alice", "bob"]
    assert board["entries"][0]["score"] == 100
    assert board["entries"][0]["rank"] == 1
    assert board["entries"][1]["score"] == 0
    assert board["entries"][1]["is_current_user"] is True
    assert board["current_user"]["username"] == "bob"
    assert board["entries"][0]["category_scores"][0]["solved"] == 1
    assert board["entries"][0]["category_scores"][0]["points"] == 100

    bob_submit = _submit(client, GOOD_FLAG)
    assert bob_submit.json()["status"] == "correct"
    board = client.get("/api/scoreboard").json()
    assert [entry["username"] for entry in board["entries"]] == ["alice", "bob"]


def test_scoreboard_tie_break_uses_earliest_last_solve(
    client: TestClient, app: FastAPI, register_user
) -> None:
    register_user("zed")
    assert _submit(client, GOOD_FLAG).json()["status"] == "correct"
    client.post("/api/auth/logout")
    register_user("amy")
    assert _submit(client, GOOD_FLAG).json()["status"] == "correct"

    base = utcnow() - timedelta(hours=2)
    with app.state.db.session() as db:
        zed_id = db.scalar(select(User.id).where(User.username == "zed"))
        amy_id = db.scalar(select(User.id).where(User.username == "amy"))
        db.execute(update(Solve).where(Solve.user_id == zed_id).values(solved_at=base))
        db.execute(update(Solve).where(Solve.user_id == amy_id).values(solved_at=base + timedelta(hours=1)))
        db.commit()

    board = client.get("/api/scoreboard").json()
    assert [entry["username"] for entry in board["entries"]] == ["zed", "amy"]
    assert board["entries"][0]["rank"] == 1
    assert board["entries"][1]["rank"] == 2
    assert board["entries"][0]["last_solved_at"].endswith("Z")


def test_dashboard_progress_activity_and_filters_after_solve(client: TestClient, register_user) -> None:
    register_user("alice")
    dashboard = client.get("/api/dashboard").json()
    assert dashboard["total_challenges"] == 1
    assert dashboard["solved_challenges"] == 0
    assert dashboard["unsolved_challenges"] == 1
    assert dashboard["total_score"] == 0
    assert dashboard["max_points"] == 100
    assert len(dashboard["progress"]) == 6
    assert dashboard["progress"][0]["key"] == "web"
    assert dashboard["progress"][0]["total"] == 1
    assert dashboard["recent_activity"] == []

    assert _submit(client, GOOD_FLAG).json()["status"] == "correct"

    dashboard = client.get("/api/dashboard").json()
    assert dashboard["solved_challenges"] == 1
    assert dashboard["unsolved_challenges"] == 0
    assert dashboard["total_score"] == 100
    assert dashboard["progress"][0]["solved"] == 1
    assert dashboard["progress"][0]["points_earned"] == 100
    assert dashboard["progress"][0]["percent"] == 100.0
    assert dashboard["recent_activity"][0]["type"] == "solved"
    assert dashboard["recent_activity"][0]["metadata"] == {"points": 100}
    assert dashboard["recent_activity"][0]["created_at"].endswith("Z")

    solved_filter = client.get("/api/challenges", params={"status": "solved"}).json()
    assert solved_filter["total"] == 1
    unsolved_filter = client.get("/api/challenges", params={"status": "unsolved"}).json()
    assert unsolved_filter["total"] == 0

    activity = client.get("/api/activity").json()
    assert activity["total"] == 1
    assert activity["items"][0]["challenge_id"] == CHALLENGE_ID


def test_origin_check_blocks_untrusted_mutating_requests(client: TestClient) -> None:
    blocked = client.post(
        "/api/auth/register",
        json={"username": "alice", "password": DEFAULT_PASSWORD},
        headers={"Origin": "http://evil.example"},
    )
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "INVALID_ORIGIN"

    allowed = client.post(
        "/api/auth/register",
        json={"username": "alice", "password": DEFAULT_PASSWORD},
        headers={"Origin": "http://testserver"},
    )
    assert allowed.status_code == 201


def test_local_dev_defaults_allow_localhost_origin_and_reject_others(tmp_path: Path) -> None:
    settings = Settings(
        _env_file=None,
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'origin.db').as_posix()}",
        session_secret="origin-test-session-secret-0123456789abcdef0123456789",
        flag_pepper="origin-test-flag-pepper-fedcba9876543210fedcba9876543210",
        challenge_root=str(FIXTURE_ROOT),
    )
    assert settings.app_port == 8001
    assert settings.frontend_origin == "http://localhost:5173"

    database = Database(settings.sqlalchemy_database_url)
    database.create_all()
    try:
        application = create_app(settings=settings, database=database)
        with TestClient(application) as local_client:
            preflight = local_client.options(
                "/api/auth/register",
                headers={
                    "Origin": "http://localhost:5173",
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "content-type",
                },
            )
            assert preflight.status_code == 200
            assert preflight.headers["access-control-allow-origin"] == "http://localhost:5173"
            assert preflight.headers["access-control-allow-credentials"] == "true"

            allowed = local_client.post(
                "/api/auth/register",
                json={"username": "localdev", "password": DEFAULT_PASSWORD},
                headers={"Origin": "http://localhost:5173"},
            )
            assert allowed.status_code == 201, allowed.text
            assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
            assert allowed.headers["access-control-allow-credentials"] == "true"

            for origin in (
                "http://127.0.0.1:5173",
                "http://localhost:5174",
                "http://localhost:5173.evil.example",
                "http://evil.example",
            ):
                rejected = local_client.post(
                    "/api/auth/register",
                    json={"username": "otheruser", "password": DEFAULT_PASSWORD},
                    headers={"Origin": origin},
                )
                assert rejected.status_code == 403, origin
                assert rejected.json()["error"]["code"] == "INVALID_ORIGIN"

            rejected_referer = local_client.post(
                "/api/auth/register",
                json={"username": "otheruser", "password": DEFAULT_PASSWORD},
                headers={"Referer": "http://evil.example/challenges"},
            )
            assert rejected_referer.status_code == 403
            assert rejected_referer.json()["error"]["code"] == "INVALID_ORIGIN"

            rejected_preflight = local_client.options(
                "/api/auth/login",
                headers={
                    "Origin": "http://evil.example",
                    "Access-Control-Request-Method": "POST",
                },
            )
            assert rejected_preflight.status_code == 400
    finally:
        database.dispose()


def test_validation_error_shape(client: TestClient) -> None:
    response = client.post("/api/auth/register", json={"username": "alice"})
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "details" in body["error"]
