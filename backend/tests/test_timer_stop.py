from datetime import UTC, datetime, timedelta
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


@pytest.fixture
def started(client: TestClient, auth_headers: Headers, category_id: int) -> Record:
    return start(client, auth_headers, category_id)


def stop(client: TestClient, headers: Headers, **kwargs: Any) -> Any:
    return client.post("/sessions/stop", headers=headers, **kwargs)


def current(client: TestClient, headers: Headers) -> Record | None:
    return client.get("/sessions/current", headers=headers).json()


@pytest.mark.parametrize("kwargs", [{}, {"json": {}}])
def test_stops_timer_and_keeps_note_when_not_sent(
    client: TestClient,
    auth_headers: Headers,
    started: Record,
    kwargs: dict[str, Any],
) -> None:
    response = stop(client, auth_headers, **kwargs)

    assert response.status_code == 200
    stopped = response.json()
    changed = {key: stopped[key] for key in ("ended_at", "updated_at")}
    assert stopped["note"] == started["note"] == "回帰分析"
    # ほかの項目も変わらない
    assert stopped == started | changed
    assert stopped["ended_at"].endswith("Z")
    ended_at = datetime.fromisoformat(stopped["ended_at"])
    assert datetime.fromisoformat(stopped["started_at"]) < ended_at
    assert ended_at <= datetime.now(UTC)
    assert current(client, auth_headers) is None


@pytest.mark.usefixtures("started")
@pytest.mark.parametrize("note", ["重回帰まで", None])
def test_overwrites_note(
    client: TestClient, auth_headers: Headers, note: str | None
) -> None:
    response = stop(client, auth_headers, json={"note": note})

    assert response.json()["note"] == note


def test_ignores_other_fields(
    client: TestClient, auth_headers: Headers, started: Record
) -> None:
    body = {"ended_at": "2000-01-01T00:00:00Z", "category_id": 999}

    response = stop(client, auth_headers, json=body)

    assert response.json()["category_id"] == started["category_id"]
    assert not response.json()["ended_at"].startswith("2000")


@pytest.mark.parametrize("stopped_once", [False, True])
def test_rejects_stop_without_running_timer(
    client: TestClient, auth_headers: Headers, category_id: int, stopped_once: bool
) -> None:
    if stopped_once:
        start(client, auth_headers, category_id)
        stop(client, auth_headers)

    assert stop(client, auth_headers).status_code == 409


def test_does_not_stop_timer_of_another_user(
    client: TestClient,
    auth_headers: Headers,
    other_auth_headers: Headers,
    started: Record,
) -> None:
    response = stop(client, other_auth_headers)

    assert response.status_code == 409
    assert current(client, auth_headers) == started


def test_allows_starting_again(
    client: TestClient, auth_headers: Headers, category_id: int, started: Record
) -> None:
    stop(client, auth_headers)

    assert start(client, auth_headers, category_id)["id"] != started["id"]


def test_stops_timer_running_over_24_hours(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    record = StudySession(
        user_id=user["id"],
        category_id=category_id,
        started_at=datetime.now(UTC) - timedelta(hours=30),
    )
    session.add(record)
    session.commit()

    assert stop(client, auth_headers).status_code == 200


@pytest.mark.usefixtures("started")
def test_stops_timer_of_archived_category(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    body = {"is_archived": True}
    client.patch(f"/categories/{category_id}", json=body, headers=auth_headers)

    assert stop(client, auth_headers).status_code == 200


def test_keeps_running_on_invalid_note(
    client: TestClient, auth_headers: Headers, started: Record
) -> None:
    response = stop(client, auth_headers, json={"note": "a" * 1001})

    assert response.status_code == 422
    assert current(client, auth_headers) == started


def test_rejects_request_without_token(client: TestClient) -> None:
    assert client.post("/sessions/stop").status_code == 401
