from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app import periods
from app.models import StudySession

Headers = dict[str, str]

# 日本では 12/4 の 0:30、UTC ではまだ 12/3
NOW = datetime(2026, 12, 3, 15, 30, tzinfo=UTC)


def utc(value: str) -> datetime:
    return datetime.fromisoformat(value).replace(tzinfo=UTC)


def create_category(client: TestClient, headers: Headers, name: str) -> int:
    response = client.post("/categories", json={"name": name}, headers=headers)
    return response.json()["id"]


@pytest.fixture
def category_id(client: TestClient, auth_headers: Headers) -> int:
    return create_category(client, auth_headers, "Statistics")


@pytest.fixture
def freeze_now(monkeypatch: pytest.MonkeyPatch) -> None:
    """「今日」がテストを実行する日で変わらないように、現在時刻を固定する。"""
    monkeypatch.setattr(periods, "utc_now", lambda: NOW)


def add_record(
    session: Session,
    user_id: int,
    category_id: int,
    started_at: str,
    *,
    running: bool = False,
) -> int:
    """UTC の開始時刻を指定して、記録を DB に直接作る。"""
    start = utc(started_at)
    record = StudySession(
        user_id=user_id,
        category_id=category_id,
        started_at=start,
        ended_at=None if running else start + timedelta(seconds=1),
    )
    session.add(record)
    session.commit()
    assert record.id is not None
    return record.id


def list_ids(client: TestClient, headers: Headers, query: str = "") -> list[int]:
    response = client.get(f"/sessions{query}", headers=headers)
    assert response.status_code == 200
    return [record["id"] for record in response.json()]


@pytest.mark.usefixtures("freeze_now")
def test_returns_records_newest_first_including_running(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    older = add_record(session, user["id"], category_id, "2026-12-01T00:00:00")
    running = add_record(
        session, user["id"], category_id, "2026-12-03T00:00:00", running=True
    )
    newer = add_record(session, user["id"], category_id, "2026-12-02T00:00:00")

    response = client.get("/sessions", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert [record["id"] for record in body] == [running, newer, older]
    assert body[0]["ended_at"] is None
    assert body[1]["started_at"] == "2026-12-02T00:00:00Z"


def test_filters_by_date_in_tokyo(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    # 日本の 12/1 は、UTC の 11/30 15:00 から 12/1 15:00 の手前まで
    add_record(session, user["id"], category_id, "2026-11-30T14:59:59")
    first = add_record(session, user["id"], category_id, "2026-11-30T15:00:00")
    last = add_record(session, user["id"], category_id, "2026-12-01T14:59:59")
    add_record(session, user["id"], category_id, "2026-12-01T15:00:00")

    ids = list_ids(client, auth_headers, "?from=2026-12-01&to=2026-12-01")

    assert ids == [last, first]


@pytest.mark.parametrize(
    ("day", "start", "end"),
    [
        # 夏時間が始まる日は23時間
        ("2026-03-08", "2026-03-08T05:00:00", "2026-03-09T04:00:00"),
        # 夏時間が終わる日は25時間
        ("2026-11-01", "2026-11-01T04:00:00", "2026-11-02T05:00:00"),
    ],
)
def test_filters_by_date_across_dst(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    day: str,
    start: str,
    end: str,
) -> None:
    body = {"timezone": "America/New_York"}
    client.patch("/users/me", json=body, headers=auth_headers)
    second = timedelta(seconds=1)
    before = (utc(start) - second).replace(tzinfo=None).isoformat()
    last = (utc(end) - second).replace(tzinfo=None).isoformat()
    add_record(session, user["id"], category_id, before)
    first_id = add_record(session, user["id"], category_id, start)
    last_id = add_record(session, user["id"], category_id, last)
    add_record(session, user["id"], category_id, end)

    ids = list_ids(client, auth_headers, f"?from={day}&to={day}")

    assert ids == [last_id, first_id]


@pytest.mark.usefixtures("freeze_now")
@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("", ["12/04", "11/30", "11/28"]),  # 今日を含む直近7日
        ("?from=2026-11-30", ["12/04", "11/30"]),  # 今日まで
        ("?to=2026-11-30", ["11/30", "11/28", "11/27"]),  # 11/30 までの7日間
    ],
)
def test_fills_omitted_dates(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    query: str,
    expected: list[str],
) -> None:
    # キーは日本の日付、値は UTC の開始時刻
    starts = {
        "11/23": "2026-11-23T14:59:59",
        "11/27": "2026-11-26T15:00:00",
        "11/28": "2026-11-27T15:00:00",
        "11/30": "2026-11-29T15:00:00",
        "12/04": "2026-12-03T15:00:00",
    }
    ids = {
        add_record(session, user["id"], category_id, start): label
        for label, start in starts.items()
    }

    labels = [ids[i] for i in list_ids(client, auth_headers, query)]

    assert labels == expected


@pytest.mark.usefixtures("freeze_now")
@pytest.mark.parametrize(
    "query",
    [
        "?from=2026-12-02&to=2026-12-01",
        "?from=2026-12-05",  # to を省略すると今日（12/4）になる
        "?from=yesterday",
        "?to=2026-02-30",
        "?category_id=abc",
    ],
)
def test_rejects_invalid_query(
    client: TestClient, auth_headers: Headers, query: str
) -> None:
    response = client.get(f"/sessions{query}", headers=auth_headers)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "query", ["?from=0001-01-01&to=9999-12-31", "?to=0001-01-01", "?to=9999-12-31"]
)
def test_accepts_dates_at_calendar_limits(
    client: TestClient, auth_headers: Headers, query: str
) -> None:
    assert list_ids(client, auth_headers, query) == []


@pytest.mark.usefixtures("freeze_now")
def test_filters_by_category(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    other_id = create_category(client, auth_headers, "Economics")
    add_record(session, user["id"], category_id, "2026-12-01T00:00:00")
    expected = add_record(session, user["id"], other_id, "2026-12-02T00:00:00")
    # アーカイブしたカテゴリでも、過去の記録は絞り込める
    body = {"is_archived": True}
    client.patch(f"/categories/{other_id}", json=body, headers=auth_headers)

    ids = list_ids(client, auth_headers, f"?category_id={other_id}")

    assert ids == [expected]


@pytest.mark.usefixtures("freeze_now")
def test_hides_records_of_another_user(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    category_id: int,
    other_auth_headers: Headers,
) -> None:
    add_record(session, user["id"], category_id, "2026-12-01T00:00:00")

    assert list_ids(client, other_auth_headers) == []


def test_hides_category_of_another_user(
    client: TestClient, other_auth_headers: Headers, category_id: int
) -> None:
    response = client.get(
        f"/sessions?category_id={category_id}", headers=other_auth_headers
    )

    assert response.status_code == 404


@pytest.mark.parametrize("unknown_id", [0, 999999, 2**31])
def test_rejects_unknown_category(
    client: TestClient, auth_headers: Headers, unknown_id: int
) -> None:
    response = client.get(f"/sessions?category_id={unknown_id}", headers=auth_headers)

    assert response.status_code == 404


def test_rejects_request_without_token(client: TestClient) -> None:
    assert client.get("/sessions").status_code == 401


@pytest.mark.parametrize(
    ("timezone", "started_at"),
    [
        # タイムゾーンのデータの版によって、時差が違うことがある地域と時刻
        ("America/Winnipeg", "2026-11-15T05:30:00"),
        ("America/Havana", "2026-11-15T04:30:00"),
    ],
)
def test_judges_date_the_same_way_as_stats(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    timezone: str,
    started_at: str,
) -> None:
    client.patch("/users/me", json={"timezone": timezone}, headers=auth_headers)
    start = utc(started_at)
    record = StudySession(
        user_id=user["id"],
        category_id=category_id,
        started_at=start,
        ended_at=start + timedelta(hours=1),
    )
    session.add(record)
    session.commit()
    query = "?from=2026-11-14&to=2026-11-15"
    response = client.get(f"/stats/daily{query}", headers=auth_headers)
    counted = [d["date"] for d in response.json()["days"] if d["total_minutes"]]

    listed = [
        day
        for day in ["2026-11-14", "2026-11-15"]
        if list_ids(client, auth_headers, f"?from={day}&to={day}")
    ]

    # どちらの日になるかはデータの版で変わるので、2つの API が一致することを確認する
    assert len(counted) == 1
    assert listed == counted


@pytest.mark.parametrize(
    ("timezone", "now"),
    [
        # タイムゾーンのデータの版によって、今日の日付が違うことがある地域と時刻
        ("America/Winnipeg", "2026-11-15T05:30:00"),
        ("America/Havana", "2026-11-15T04:30:00"),
    ],
)
def test_includes_record_started_now_by_default(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    monkeypatch: pytest.MonkeyPatch,
    timezone: str,
    now: str,
) -> None:
    client.patch("/users/me", json={"timezone": timezone}, headers=auth_headers)
    monkeypatch.setattr(periods, "utc_now", lambda: utc(now))
    record_id = add_record(session, user["id"], category_id, now, running=True)

    # 期間を省略すると今日が最後の日になるので、今始めた記録は必ず含まれる
    assert list_ids(client, auth_headers) == [record_id]
