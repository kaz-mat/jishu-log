from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.models import StudySession
from app.routers import sessions

Headers = dict[str, str]


def create_category(client: TestClient, headers: Headers, name: str) -> int:
    response = client.post("/categories", json={"name": name}, headers=headers)
    return response.json()["id"]


def archive(client: TestClient, headers: Headers, category_id: int) -> None:
    body = {"is_archived": True}
    client.patch(f"/categories/{category_id}", json=body, headers=headers)


def start(client: TestClient, headers: Headers, **body: Any) -> Any:
    return client.post("/sessions/start", json=body, headers=headers)


@pytest.fixture
def category_id(client: TestClient, auth_headers: Headers) -> int:
    return create_category(client, auth_headers, "Statistics")


def test_starts_timer(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    before = datetime.now(UTC)

    response = start(client, auth_headers, category_id=category_id)

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {
        "id",
        "category_id",
        "started_at",
        "ended_at",
        "note",
        "created_at",
        "updated_at",
    }
    assert body["category_id"] == category_id
    assert body["ended_at"] is None
    assert body["note"] is None
    assert body["started_at"].endswith("Z")
    assert before <= datetime.fromisoformat(body["started_at"]) <= datetime.now(UTC)


def test_decides_owner_and_time_on_server(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    start(
        client,
        auth_headers,
        category_id=category_id,
        note="回帰分析",
        user_id=user["id"] + 999,
        started_at="2000-01-01T00:00:00Z",
        ended_at="2000-01-01T01:00:00Z",
    )

    record = session.exec(select(StudySession)).one()
    assert record.user_id == user["id"]
    assert record.note == "回帰分析"
    assert record.started_at.year != 2000
    assert record.ended_at is None


def test_rejects_start_while_running(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    start(client, auth_headers, category_id=category_id)
    other_id = create_category(client, auth_headers, "Economics")

    response = start(client, auth_headers, category_id=other_id)

    assert response.status_code == 409


def test_converts_constraint_violation_to_409(
    client: TestClient,
    session: Session,
    auth_headers: Headers,
    category_id: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    start(client, auth_headers, category_id=category_id)
    # 同時のリクエストが API の確認をすり抜けた状況を作る
    monkeypatch.setattr(sessions, "find_running", lambda *args: None)

    response = start(client, auth_headers, category_id=category_id)

    assert response.status_code == 409
    assert len(session.exec(select(StudySession)).all()) == 1


def test_allows_each_user_to_run_a_timer(
    client: TestClient,
    auth_headers: Headers,
    other_auth_headers: Headers,
    category_id: int,
) -> None:
    start(client, auth_headers, category_id=category_id)
    other_id = create_category(client, other_auth_headers, "Statistics")

    response = start(client, other_auth_headers, category_id=other_id)

    assert response.status_code == 201


def test_hides_category_of_another_user(
    client: TestClient, other_auth_headers: Headers, category_id: int
) -> None:
    response = start(client, other_auth_headers, category_id=category_id)

    assert response.status_code == 404


@pytest.mark.parametrize("unknown_id", [0, -1, 2**31, 2**63])
def test_rejects_unknown_category(
    client: TestClient, auth_headers: Headers, unknown_id: int
) -> None:
    assert start(client, auth_headers, category_id=unknown_id).status_code == 404


@pytest.mark.parametrize("running", [False, True])
def test_rejects_archived_category(
    client: TestClient, auth_headers: Headers, category_id: int, running: bool
) -> None:
    if running:
        # 計測中でも、カテゴリの確認が先なので 422 になる
        start(client, auth_headers, category_id=category_id)
    archive(client, auth_headers, category_id)

    response = start(client, auth_headers, category_id=category_id)

    assert response.status_code == 422


@pytest.mark.parametrize(("length", "status"), [(1000, 201), (1001, 422)])
def test_checks_note_length(
    client: TestClient,
    auth_headers: Headers,
    category_id: int,
    length: int,
    status: int,
) -> None:
    response = start(client, auth_headers, category_id=category_id, note="a" * length)

    assert response.status_code == status


@pytest.mark.parametrize("body", [{}, {"category_id": None}, {"category_id": "abc"}])
def test_rejects_invalid_category_id(
    client: TestClient, auth_headers: Headers, body: dict[str, Any]
) -> None:
    assert start(client, auth_headers, **body).status_code == 422


def test_rejects_request_without_token(client: TestClient) -> None:
    assert start(client, {}, category_id=1).status_code == 401
