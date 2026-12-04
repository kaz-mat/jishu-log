from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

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


def archive(client: TestClient, headers: Headers, category_id: int) -> None:
    body = {"is_archived": True}
    client.patch(f"/categories/{category_id}", json=body, headers=headers)


@pytest.fixture
def category_id(client: TestClient, auth_headers: Headers) -> int:
    return create_category(client, auth_headers, "Statistics")


def add_record(
    session: Session,
    user_id: int,
    category_id: int,
    start: float,
    end: float | None,
) -> int:
    """BASE からの時間を指定して、記録を DB に直接作る。end が None なら計測中。"""
    record = StudySession(
        user_id=user_id,
        category_id=category_id,
        started_at=BASE + timedelta(hours=start),
        ended_at=None if end is None else BASE + timedelta(hours=end),
        note="回帰分析",
    )
    session.add(record)
    session.commit()
    assert record.id is not None
    return record.id


@pytest.fixture
def record_id(session: Session, user: dict[str, Any], category_id: int) -> int:
    """BASE から1時間の、終了した記録。"""
    return add_record(session, user["id"], category_id, 0, 1)


@pytest.fixture
def running_id(session: Session, user: dict[str, Any], category_id: int) -> int:
    """BASE に開始した、計測中の記録。"""
    return add_record(session, user["id"], category_id, 0, None)


def update(client: TestClient, headers: Headers, record_id: int, **body: Any) -> Any:
    return client.patch(f"/sessions/{record_id}", json=body, headers=headers)


def test_changes_only_sent_fields(
    client: TestClient, auth_headers: Headers, category_id: int, record_id: int
) -> None:
    response = update(client, auth_headers, record_id, note="仮説検定")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == record_id
    assert body["category_id"] == category_id
    assert body["started_at"] == "2026-12-01T09:00:00Z"
    assert body["ended_at"] == "2026-12-01T10:00:00Z"
    assert body["note"] == "仮説検定"


def test_changes_times_and_category(
    client: TestClient, auth_headers: Headers, record_id: int
) -> None:
    other_id = create_category(client, auth_headers, "Economics")

    response = update(
        client,
        auth_headers,
        record_id,
        category_id=other_id,
        started_at="2026-12-01T19:00:00+09:00",
        ended_at="2026-12-01T20:30:00+09:00",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["category_id"] == other_id
    assert body["started_at"] == "2026-12-01T10:00:00Z"
    assert body["ended_at"] == "2026-12-01T11:30:00Z"
    assert body["note"] == "回帰分析"


def test_clears_note_with_null(
    client: TestClient, auth_headers: Headers, record_id: int
) -> None:
    response = update(client, auth_headers, record_id, note=None)

    assert response.status_code == 200
    assert response.json()["note"] is None


@pytest.mark.parametrize(
    "body",
    [
        {"category_id": None},
        {"started_at": None},
        {"ended_at": None},  # 終了した記録は、計測中に戻せない
        {"started_at": "2026-12-01T09:00:00"},  # タイムゾーンがない
        {"ended_at": "yesterday"},
        {"note": "a" * 1001},
    ],
)
def test_rejects_invalid_value(
    client: TestClient, auth_headers: Headers, record_id: int, body: dict[str, Any]
) -> None:
    assert update(client, auth_headers, record_id, **body).status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        {"started_at": at(1)},  # 開始が終了と同じ
        {"ended_at": at(-1)},  # 終了が開始より前
        {"started_at": at(-24)},  # 25時間になる
        {"ended_at": "2999-01-01T00:00:00Z"},  # 未来
    ],
)
def test_checks_new_period(
    client: TestClient, auth_headers: Headers, record_id: int, body: dict[str, Any]
) -> None:
    assert update(client, auth_headers, record_id, **body).status_code == 422


@pytest.mark.parametrize(
    ("body", "status"),
    [
        ({"ended_at": at(2)}, 200),  # 次の記録と隣り合う
        ({"started_at": at(0.5), "ended_at": at(1.5)}, 200),  # 自分の元の時間とは重なる
        ({"ended_at": at(2.5)}, 409),  # 次の記録と重なる
    ],
)
def test_checks_overlap_excluding_itself(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    record_id: int,
    body: dict[str, Any],
    status: int,
) -> None:
    add_record(session, user["id"], category_id, 2, 3)

    assert update(client, auth_headers, record_id, **body).status_code == status


def test_converts_constraint_violation_to_409(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    record_id: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    add_record(session, user["id"], category_id, 2, 3)
    # 同時のリクエストが API の確認をすり抜けた状況を作る
    monkeypatch.setattr(sessions, "check_overlap", lambda *args, **kwargs: None)

    response = update(client, auth_headers, record_id, ended_at=at(2.5))

    assert response.status_code == 409
    record = session.get(StudySession, record_id)
    assert record is not None
    assert record.ended_at == BASE + timedelta(hours=1)


def test_edits_note_and_category_of_record_over_24_hours(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    long_id = add_record(session, user["id"], category_id, 0, 30)
    other_id = create_category(client, auth_headers, "Economics")

    response = update(client, auth_headers, long_id, note="仮説検定")
    assert response.status_code == 200

    response = update(client, auth_headers, long_id, category_id=other_id)
    assert response.status_code == 200

    # 時刻を送ると、24時間の確認を行う
    response = update(client, auth_headers, long_id, ended_at=at(29))
    assert response.status_code == 422

    response = update(client, auth_headers, long_id, ended_at=at(24))
    assert response.status_code == 200


@pytest.mark.parametrize("body", [{"note": "仮説検定"}, {"ended_at": None}, {}])
def test_keeps_record_running(
    client: TestClient, auth_headers: Headers, running_id: int, body: dict[str, Any]
) -> None:
    response = update(client, auth_headers, running_id, **body)

    assert response.status_code == 200
    assert response.json()["ended_at"] is None


def test_stops_running_record_with_end_time(
    client: TestClient, auth_headers: Headers, running_id: int
) -> None:
    response = update(client, auth_headers, running_id, ended_at=at(1))

    assert response.status_code == 200
    assert response.json()["ended_at"] == "2026-12-01T10:00:00Z"
    assert client.get("/sessions/current", headers=auth_headers).json() is None


@pytest.mark.parametrize(
    ("body", "status"),
    [
        ({"started_at": at(-1)}, 200),  # 前の記録と隣り合う
        ({"started_at": at(-48)}, 409),  # 前の記録と重なる
        ({"started_at": "2999-01-01T00:00:00Z"}, 422),  # 未来
        ({"ended_at": at(25)}, 422),  # 停止すると25時間になる
    ],
)
def test_checks_times_of_running_record(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    running_id: int,
    body: dict[str, Any],
    status: int,
) -> None:
    add_record(session, user["id"], category_id, -2, -1)

    assert update(client, auth_headers, running_id, **body).status_code == status


def test_rejects_change_to_archived_category(
    client: TestClient, auth_headers: Headers, record_id: int
) -> None:
    archived_id = create_category(client, auth_headers, "Economics")
    archive(client, auth_headers, archived_id)

    response = update(client, auth_headers, record_id, category_id=archived_id)

    assert response.status_code == 422


def test_edits_record_already_in_archived_category(
    client: TestClient, auth_headers: Headers, category_id: int, record_id: int
) -> None:
    archive(client, auth_headers, category_id)

    response = update(
        client,
        auth_headers,
        record_id,
        category_id=category_id,
        ended_at=at(2),
    )

    assert response.status_code == 200


@pytest.mark.parametrize("unknown_id", [0, 999999, 2**31])
def test_rejects_unknown_category(
    client: TestClient, auth_headers: Headers, record_id: int, unknown_id: int
) -> None:
    response = update(client, auth_headers, record_id, category_id=unknown_id)

    assert response.status_code == 404


def test_hides_category_of_another_user(
    client: TestClient,
    auth_headers: Headers,
    other_auth_headers: Headers,
    record_id: int,
) -> None:
    other_id = create_category(client, other_auth_headers, "Statistics")

    response = update(client, auth_headers, record_id, category_id=other_id)

    assert response.status_code == 404


def test_hides_record_of_another_user(
    client: TestClient,
    session: Session,
    other_auth_headers: Headers,
    record_id: int,
) -> None:
    response = update(client, other_auth_headers, record_id, note="書き換え")

    assert response.status_code == 404
    record = session.get(StudySession, record_id)
    assert record is not None
    assert record.note == "回帰分析"


@pytest.mark.parametrize("unknown_id", [0, 999999, 2**31])
def test_rejects_unknown_record(
    client: TestClient, auth_headers: Headers, unknown_id: int
) -> None:
    assert update(client, auth_headers, unknown_id, note="a").status_code == 404


def test_rejects_request_without_token(client: TestClient) -> None:
    assert update(client, {}, 1, note="a").status_code == 401
