from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.models import StudySession
from app.routers import sessions

Headers = dict[str, str]

BASE = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


def at(hours: float) -> str:
    """BASE からの経過時間を、ISO 8601 の文字列にする。"""
    return (BASE + timedelta(hours=hours)).isoformat()


def create_category(client: TestClient, headers: Headers, name: str) -> int:
    response = client.post("/categories", json={"name": name}, headers=headers)
    return response.json()["id"]


@pytest.fixture
def category_id(client: TestClient, auth_headers: Headers) -> int:
    return create_category(client, auth_headers, "Statistics")


def create(client: TestClient, headers: Headers, **body: Any) -> Any:
    return client.post("/sessions", json=body, headers=headers)


def test_creates_record(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    response = create(
        client,
        auth_headers,
        category_id=category_id,
        started_at="2026-12-01T18:00:00+09:00",
        ended_at="2026-12-01T19:30:00+09:00",
        note="回帰分析",
    )

    assert response.status_code == 201
    body = response.json()
    assert body["category_id"] == category_id
    assert body["started_at"] == "2026-12-01T09:00:00Z"
    assert body["ended_at"] == "2026-12-01T10:30:00Z"
    assert body["note"] == "回帰分析"


def test_assigns_current_user_as_owner(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    create(
        client,
        auth_headers,
        category_id=category_id,
        started_at=at(0),
        ended_at=at(1),
        user_id=user["id"] + 999,
    )

    assert session.exec(select(StudySession)).one().user_id == user["id"]


@pytest.mark.parametrize(
    ("end", "status"),
    [
        (24, 201),
        (24 + 1 / 3600, 422),  # 上限を1秒超える
        (0, 422),
        (-1, 422),
    ],
)
def test_checks_duration(
    client: TestClient,
    auth_headers: Headers,
    category_id: int,
    end: float,
    status: int,
) -> None:
    response = create(
        client,
        auth_headers,
        category_id=category_id,
        started_at=at(0),
        ended_at=at(end),
    )

    assert response.status_code == status


@pytest.mark.parametrize(("start", "end"), [(-1, 1), (1, 2)])
def test_rejects_future_time(
    client: TestClient,
    auth_headers: Headers,
    category_id: int,
    start: int,
    end: int,
) -> None:
    now = datetime.now(UTC)

    response = create(
        client,
        auth_headers,
        category_id=category_id,
        started_at=(now + timedelta(hours=start)).isoformat(),
        ended_at=(now + timedelta(hours=end)).isoformat(),
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {"started_at": "2026-12-01T09:00:00"},  # タイムゾーンがない
        {"ended_at": "2026-12-01T10:00:00"},  # タイムゾーンがない
        {"started_at": None},
        {"ended_at": None},
        {"category_id": None},
        {"started_at": "yesterday"},
        {"note": "a" * 1001},
    ],
)
def test_rejects_invalid_value(
    client: TestClient,
    auth_headers: Headers,
    category_id: int,
    change: dict[str, Any],
) -> None:
    body = {"category_id": category_id, "started_at": at(0), "ended_at": at(1)}

    response = create(client, auth_headers, **(body | change))

    assert response.status_code == 422


@pytest.mark.parametrize("missing", ["category_id", "started_at", "ended_at"])
def test_rejects_missing_field(
    client: TestClient, auth_headers: Headers, category_id: int, missing: str
) -> None:
    body = {"category_id": category_id, "started_at": at(0), "ended_at": at(1)}
    del body[missing]

    assert create(client, auth_headers, **body).status_code == 422


@pytest.mark.parametrize(
    ("start", "end", "status"),
    [
        (0, 2, 409),  # 同じ時間
        (0.5, 1.5, 409),  # 内側
        (-1, 3, 409),  # 全体を含む
        (-1, 0.5, 409),  # 前の部分が重なる
        (1.5, 3, 409),  # 後ろの部分が重なる
        (-1, 0, 201),  # 直前に隣り合う
        (2, 3, 201),  # 直後に隣り合う
    ],
)
def test_checks_overlap(
    client: TestClient,
    auth_headers: Headers,
    category_id: int,
    start: float,
    end: float,
    status: int,
) -> None:
    create(
        client, auth_headers, category_id=category_id, started_at=at(0), ended_at=at(2)
    )
    # 別のカテゴリでも、同じユーザーなら重ねられない
    other_id = create_category(client, auth_headers, "Economics")

    response = create(
        client,
        auth_headers,
        category_id=other_id,
        started_at=at(start),
        ended_at=at(end),
    )

    assert response.status_code == status


@pytest.mark.parametrize(
    ("start", "end", "status"),
    [(-1, 0, 201), (-1, 0.5, 409), (5, 6, 409)],
)
def test_checks_overlap_with_running_record(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    start: float,
    end: float,
    status: int,
) -> None:
    running = StudySession(user_id=user["id"], category_id=category_id, started_at=BASE)
    session.add(running)
    session.commit()

    response = create(
        client,
        auth_headers,
        category_id=category_id,
        started_at=at(start),
        ended_at=at(end),
    )

    assert response.status_code == status


def test_converts_constraint_violation_to_409(
    client: TestClient,
    session: Session,
    auth_headers: Headers,
    category_id: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    body = {"category_id": category_id, "started_at": at(0), "ended_at": at(1)}
    create(client, auth_headers, **body)
    # 同時のリクエストが API の確認をすり抜けた状況を作る
    monkeypatch.setattr(sessions, "check_overlap", lambda *args, **kwargs: None)

    response = create(client, auth_headers, **body)

    assert response.status_code == 409
    assert len(session.exec(select(StudySession)).all()) == 1


def test_allows_same_time_as_another_user(
    client: TestClient,
    auth_headers: Headers,
    other_auth_headers: Headers,
    category_id: int,
) -> None:
    create(
        client, auth_headers, category_id=category_id, started_at=at(0), ended_at=at(1)
    )
    other_id = create_category(client, other_auth_headers, "Statistics")

    response = create(
        client,
        other_auth_headers,
        category_id=other_id,
        started_at=at(0),
        ended_at=at(1),
    )

    assert response.status_code == 201


def test_hides_category_of_another_user(
    client: TestClient, other_auth_headers: Headers, category_id: int
) -> None:
    response = create(
        client,
        other_auth_headers,
        category_id=category_id,
        started_at=at(0),
        ended_at=at(1),
    )

    assert response.status_code == 404


def test_rejects_archived_category(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    body = {"is_archived": True}
    client.patch(f"/categories/{category_id}", json=body, headers=auth_headers)

    response = create(
        client, auth_headers, category_id=category_id, started_at=at(0), ended_at=at(1)
    )

    assert response.status_code == 422


def test_rejects_request_without_token(client: TestClient) -> None:
    response = create(client, {}, category_id=1, started_at=at(0), ended_at=at(1))

    assert response.status_code == 401
