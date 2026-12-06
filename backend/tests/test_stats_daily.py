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


def create_category(
    client: TestClient, headers: Headers, name: str, color: str = "#4F8EF7"
) -> int:
    body = {"name": name, "color": color}
    return client.post("/categories", json=body, headers=headers).json()["id"]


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
    seconds: int | None = 3600,
) -> None:
    """UTC の開始時刻と長さを指定して、記録を DB に直接作る。None は計測中。"""
    start = datetime.fromisoformat(started_at).replace(tzinfo=UTC)
    end = None if seconds is None else start + timedelta(seconds=seconds)
    record = StudySession(
        user_id=user_id, category_id=category_id, started_at=start, ended_at=end
    )
    session.add(record)
    session.commit()


def daily(client: TestClient, headers: Headers, first: str, last: str) -> Any:
    response = client.get(f"/stats/daily?from={first}&to={last}", headers=headers)
    assert response.status_code == 200
    return response.json()["days"]


def totals(days: list[dict[str, Any]]) -> dict[str, int]:
    return {day["date"]: day["total_minutes"] for day in days}


def test_returns_totals_by_day_and_category(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    economics_id = create_category(client, auth_headers, "Economics", "#A78BFA")
    # 登録の順とは逆に記録しても、内訳はカテゴリの登録順になる
    add_record(session, user["id"], economics_id, "2026-11-26T00:00:00", 85 * 60)
    add_record(session, user["id"], category_id, "2026-11-26T03:00:00", 100 * 60)
    add_record(session, user["id"], category_id, "2026-11-26T06:00:00", 15 * 60)

    days = daily(client, auth_headers, "2026-11-26", "2026-11-27")

    assert days == [
        {
            "date": "2026-11-26",
            "total_minutes": 200,
            "by_category": [
                {
                    "category_id": category_id,
                    "name": "Statistics",
                    "color": "#4F8EF7",
                    "minutes": 115,
                },
                {
                    "category_id": economics_id,
                    "name": "Economics",
                    "color": "#A78BFA",
                    "minutes": 85,
                },
            ],
        },
        {"date": "2026-11-27", "total_minutes": 0, "by_category": []},
    ]


def test_splits_record_at_midnight_in_tokyo(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    # 日本の 11/30 23:30 から 12/1 0:30 まで。0時で分けて、30分ずつ数える
    add_record(session, user["id"], category_id, "2026-11-30T14:30:00")
    # 日本の 12/2 0:00 ちょうどに始まる記録は、12/1 に入らない
    add_record(session, user["id"], category_id, "2026-12-01T15:00:00", 600)

    days = daily(client, auth_headers, "2026-11-30", "2026-12-02")

    assert totals(days) == {"2026-11-30": 30, "2026-12-01": 30, "2026-12-02": 10}


def test_does_not_count_record_ending_exactly_at_midnight_on_next_day(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    # 日本の 12/1 23:00 から 12/2 0:00 ちょうどまで
    add_record(session, user["id"], category_id, "2026-12-01T14:00:00")

    days = daily(client, auth_headers, "2026-12-01", "2026-12-02")

    assert totals(days) == {"2026-12-01": 60, "2026-12-02": 0}


def test_splits_long_record_over_many_days(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    # 日本の 11/29 20:00 から 12/2 4:00 まで（56時間）。止め忘れを想定
    add_record(session, user["id"], category_id, "2026-11-29T11:00:00", 56 * 3600)

    days = daily(client, auth_headers, "2026-11-29", "2026-12-02")

    assert totals(days) == {
        "2026-11-29": 4 * 60,
        "2026-11-30": 24 * 60,
        "2026-12-01": 24 * 60,
        "2026-12-02": 4 * 60,
    }


def test_counts_part_of_record_that_started_before_period(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    # 日本の 11/30 23:30 から 12/1 0:30 まで。期間は 12/1 だけ
    add_record(session, user["id"], category_id, "2026-11-30T14:30:00")

    days = daily(client, auth_headers, "2026-12-01", "2026-12-01")

    assert totals(days) == {"2026-12-01": 30}


def test_splits_by_category(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    economics_id = create_category(client, auth_headers, "Economics", "#A78BFA")
    # 日本の 11/30 23:00 から 12/1 1:00 まで（Economics）と、12/1 1:00 から1時間（Statistics）
    add_record(session, user["id"], economics_id, "2026-11-30T14:00:00", 2 * 3600)
    add_record(session, user["id"], category_id, "2026-11-30T16:00:00")

    [first, second] = daily(client, auth_headers, "2026-11-30", "2026-12-01")

    assert [(c["category_id"], c["minutes"]) for c in first["by_category"]] == [
        (economics_id, 60)
    ]
    assert [(c["category_id"], c["minutes"]) for c in second["by_category"]] == [
        (category_id, 60),
        (economics_id, 60),
    ]


@pytest.mark.parametrize(
    ("day", "start", "end"),
    [
        # 夏時間が始まる日は23時間
        ("2026-03-08", "2026-03-08T05:00:00", "2026-03-09T04:00:00"),
        # 夏時間が終わる日は25時間
        ("2026-11-01", "2026-11-01T04:00:00", "2026-11-02T05:00:00"),
    ],
)
def test_splits_days_across_dst(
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
    first = datetime.fromisoformat(start)
    next_day = datetime.fromisoformat(end)
    # 日の境目の前後に、長さの違う記録を置く
    for started_at, minutes in [
        (first - timedelta(minutes=1), 1),
        (first, 2),
        (next_day - timedelta(minutes=4), 4),
        (next_day, 8),
    ]:
        add_record(
            session, user["id"], category_id, started_at.isoformat(), minutes * 60
        )

    days = daily(client, auth_headers, day, day)

    assert totals(days) == {day: 6}


@pytest.mark.parametrize(
    ("day", "start", "end", "minutes"),
    [
        # 夏時間が始まる日は23時間、終わる日は25時間
        ("2026-03-08", "2026-03-08T05:00:00", "2026-03-09T04:00:00", 23 * 60),
        ("2026-11-01", "2026-11-01T04:00:00", "2026-11-02T05:00:00", 25 * 60),
    ],
)
def test_total_of_day_covered_by_records_across_dst_is_length_of_day(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    day: str,
    start: str,
    end: str,
    minutes: int,
) -> None:
    body = {"timezone": "America/New_York"}
    client.patch("/users/me", json=body, headers=auth_headers)
    first = datetime.fromisoformat(start)
    last = datetime.fromisoformat(end)
    # 前日の夜から翌日の朝まで、2件の記録で途切れなくつなぐ
    middle = first + timedelta(hours=12)
    before = first - timedelta(hours=2)
    after = last + timedelta(hours=2)
    for started_at, ended_at in [(before, middle), (middle, after)]:
        seconds = int((ended_at - started_at).total_seconds())
        add_record(session, user["id"], category_id, started_at.isoformat(), seconds)

    days = daily(client, auth_headers, day, day)

    assert totals(days) == {day: minutes}


def test_recalculates_after_timezone_change(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    add_record(session, user["id"], category_id, "2026-11-30T20:00:00")
    days = daily(client, auth_headers, "2026-11-30", "2026-12-01")
    assert totals(days) == {"2026-11-30": 0, "2026-12-01": 60}

    client.patch("/users/me", json={"timezone": "UTC"}, headers=auth_headers)

    days = daily(client, auth_headers, "2026-11-30", "2026-12-01")
    assert totals(days) == {"2026-11-30": 60, "2026-12-01": 0}


def test_adds_seconds_before_converting_to_minutes(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    short_id = create_category(client, auth_headers, "Economics")
    add_record(session, user["id"], category_id, "2026-12-01T00:00:00", 90)
    add_record(session, user["id"], category_id, "2026-12-01T01:00:00", 90)
    add_record(session, user["id"], short_id, "2026-12-01T02:00:00", 59)

    [day] = daily(client, auth_headers, "2026-12-01", "2026-12-01")

    # 合計は 239 秒。1分未満のカテゴリは内訳に出さないが、秒は合計に入る
    assert day["total_minutes"] == 3
    assert [(c["category_id"], c["minutes"]) for c in day["by_category"]] == [
        (category_id, 3)
    ]


def test_excludes_running_and_includes_archived(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    add_record(session, user["id"], category_id, "2026-12-01T00:00:00")
    add_record(session, user["id"], category_id, "2026-12-01T02:00:00", None)
    body = {"is_archived": True}
    client.patch(f"/categories/{category_id}", json=body, headers=auth_headers)

    [day] = daily(client, auth_headers, "2026-12-01", "2026-12-01")

    assert day["total_minutes"] == 60


def test_excludes_records_of_another_user(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    category_id: int,
    other_auth_headers: Headers,
) -> None:
    add_record(session, user["id"], category_id, "2026-12-01T00:00:00")

    [day] = daily(client, other_auth_headers, "2026-12-01", "2026-12-01")

    assert day == {"date": "2026-12-01", "total_minutes": 0, "by_category": []}


@pytest.mark.usefixtures("freeze_now")
def test_returns_last_7_days_by_default(
    client: TestClient, auth_headers: Headers
) -> None:
    response = client.get("/stats/daily", headers=auth_headers)

    assert response.status_code == 200
    dates = [day["date"] for day in response.json()["days"]]
    assert len(dates) == 7
    assert (dates[0], dates[-1]) == ("2026-11-28", "2026-12-04")


@pytest.mark.parametrize(
    ("first", "last", "count"),
    [
        ("2025-12-01", "2026-12-01", 366),
        ("0001-01-01", "0001-01-01", 1),
        ("9999-12-31", "9999-12-31", 1),
    ],
)
def test_accepts_period_at_limits(
    client: TestClient, auth_headers: Headers, first: str, last: str, count: int
) -> None:
    assert len(daily(client, auth_headers, first, last)) == count


@pytest.mark.parametrize(
    "query",
    [
        "?from=2025-11-30&to=2026-12-01",  # 367日
        "?from=2026-12-02&to=2026-12-01",
        "?from=yesterday",
    ],
)
def test_rejects_invalid_period(
    client: TestClient, auth_headers: Headers, query: str
) -> None:
    response = client.get(f"/stats/daily{query}", headers=auth_headers)

    assert response.status_code == 422


def test_rejects_request_without_token(client: TestClient) -> None:
    assert client.get("/stats/daily").status_code == 401
