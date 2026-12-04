from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models import StudySession

Headers = dict[str, str]
Record = dict[str, Any]


@pytest.fixture
def category_id(client: TestClient, auth_headers: Headers) -> int:
    body = {"name": "Statistics"}
    return client.post("/categories", json=body, headers=auth_headers).json()["id"]


def start(client: TestClient, headers: Headers, category_id: int) -> Record:
    body = {"category_id": category_id, "note": "回帰分析"}
    return client.post("/sessions/start", json=body, headers=headers).json()


def current(client: TestClient, headers: Headers) -> Record | None:
    response = client.get("/sessions/current", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_returns_null_without_records(
    client: TestClient, auth_headers: Headers
) -> None:
    assert current(client, auth_headers) is None


def test_returns_running_record(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    started = start(client, auth_headers, category_id)

    assert current(client, auth_headers) == started


def test_ignores_finished_records(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    record = StudySession(
        user_id=user["id"],
        category_id=category_id,
        started_at=datetime(2026, 12, 1, 9, tzinfo=UTC),
        ended_at=datetime(2026, 12, 1, 10, tzinfo=UTC),
    )
    session.add(record)
    session.commit()

    assert current(client, auth_headers) is None


def test_hides_record_of_another_user(
    client: TestClient,
    auth_headers: Headers,
    other_auth_headers: Headers,
    category_id: int,
) -> None:
    start(client, auth_headers, category_id)

    assert current(client, other_auth_headers) is None


def test_returns_record_of_archived_category(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    started = start(client, auth_headers, category_id)
    body = {"is_archived": True}
    client.patch(f"/categories/{category_id}", json=body, headers=auth_headers)

    assert current(client, auth_headers) == started


def test_rejects_request_without_token(client: TestClient) -> None:
    assert client.get("/sessions/current").status_code == 401
