from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models import StudySession

Headers = dict[str, str]

BASE = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


@pytest.fixture
def category_id(client: TestClient, auth_headers: Headers) -> int:
    body = {"name": "Statistics"}
    return client.post("/categories", json=body, headers=auth_headers).json()["id"]


def add_record(
    session: Session, user_id: int, category_id: int, *, running: bool = False
) -> int:
    """BASE から始まる記録を DB に直接作る。"""
    record = StudySession(
        user_id=user_id,
        category_id=category_id,
        started_at=BASE,
        ended_at=None if running else BASE + timedelta(hours=1),
    )
    session.add(record)
    session.commit()
    assert record.id is not None
    return record.id


@pytest.fixture
def record_id(session: Session, user: dict[str, Any], category_id: int) -> int:
    return add_record(session, user["id"], category_id)


def test_deletes_record(
    client: TestClient, session: Session, auth_headers: Headers, record_id: int
) -> None:
    response = client.delete(f"/sessions/{record_id}", headers=auth_headers)

    assert response.status_code == 204
    assert response.content == b""
    assert session.get(StudySession, record_id) is None


def test_deletes_running_record(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    running_id = add_record(session, user["id"], category_id, running=True)

    response = client.delete(f"/sessions/{running_id}", headers=auth_headers)

    assert response.status_code == 204
    assert client.get("/sessions/current", headers=auth_headers).json() is None


def test_returns_404_for_deleted_record(
    client: TestClient, auth_headers: Headers, record_id: int
) -> None:
    response = client.delete(f"/sessions/{record_id}", headers=auth_headers)
    assert response.status_code == 204

    response = client.delete(f"/sessions/{record_id}", headers=auth_headers)
    assert response.status_code == 404


def test_hides_record_of_another_user(
    client: TestClient,
    session: Session,
    other_auth_headers: Headers,
    record_id: int,
) -> None:
    response = client.delete(f"/sessions/{record_id}", headers=other_auth_headers)

    assert response.status_code == 404
    assert session.get(StudySession, record_id) is not None


@pytest.mark.parametrize("unknown_id", [0, 999999, 2**31])
def test_rejects_unknown_record(
    client: TestClient, auth_headers: Headers, unknown_id: int
) -> None:
    response = client.delete(f"/sessions/{unknown_id}", headers=auth_headers)

    assert response.status_code == 404


def test_rejects_request_without_token(client: TestClient) -> None:
    assert client.delete("/sessions/1").status_code == 401
