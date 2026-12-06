from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app import periods
from tests.test_stats_daily import add_record, create_category

Headers = dict[str, str]

# 日本では 12/2 の 21:00
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def freeze_now(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(periods, "utc_now", lambda: NOW)


@pytest.fixture
def category_id(client: TestClient, auth_headers: Headers) -> int:
    return create_category(client, auth_headers, "Statistics")


def summary(client: TestClient, headers: Headers, query: str = "") -> Any:
    response = client.get(f"/stats/summary{query}", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_returns_summary(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    for day, minutes in [
        ("2026-11-26", 200),
        ("2026-11-29", 50),
        ("2026-11-30", 40),
        ("2026-12-01", 40),
        ("2026-12-02", 42),
    ]:
        add_record(session, user["id"], category_id, f"{day}T00:00:00", minutes * 60)

    body = summary(client, auth_headers, "?from=2026-11-26&to=2026-12-02")

    assert body == {
        "range": {"from": "2026-11-26", "to": "2026-12-02", "days": 7},
        "today_minutes": 42,
        "range_total_minutes": 372,
        "daily_average_minutes": 53,
        "streak_days": 4,
    }


def test_returns_zeros_without_records(
    client: TestClient, auth_headers: Headers
) -> None:
    assert summary(client, auth_headers) == {
        "range": {"from": "2026-11-26", "to": "2026-12-02", "days": 7},
        "today_minutes": 0,
        "range_total_minutes": 0,
        "daily_average_minutes": 0,
        "streak_days": 0,
    }


def test_returns_today_and_streak_regardless_of_period(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    add_record(session, user["id"], category_id, "2026-12-01T00:00:00")
    add_record(session, user["id"], category_id, "2026-12-02T00:00:00", 600)

    body = summary(client, auth_headers, "?from=2026-10-01&to=2026-10-01")

    assert body["range_total_minutes"] == 0
    assert body["today_minutes"] == 10
    assert body["streak_days"] == 2


def test_counts_day_with_total_of_at_least_one_minute(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    other_id = create_category(client, auth_headers, "Economics")
    # 11/30 は59秒、12/1 は2つのカテゴリで合わせて60秒
    add_record(session, user["id"], category_id, "2026-11-30T00:00:00", 59)
    add_record(session, user["id"], category_id, "2026-12-01T00:00:00", 30)
    add_record(session, user["id"], other_id, "2026-12-01T01:00:00", 30)

    assert summary(client, auth_headers)["streak_days"] == 1


def test_counts_streak_by_date_in_user_timezone(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    # UTC ではどちらも 12/1 だが、日本では 12/1 と 12/2
    add_record(session, user["id"], category_id, "2026-12-01T01:00:00", 600)
    add_record(session, user["id"], category_id, "2026-12-01T16:00:00", 600)

    assert summary(client, auth_headers)["streak_days"] == 2

    client.patch("/users/me", json={"timezone": "UTC"}, headers=auth_headers)

    assert summary(client, auth_headers)["streak_days"] == 1


def test_counts_part_of_record_after_midnight_as_today(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    # 日本の 12/1 23:30 から 12/2 0:30 まで。今日（12/2）の分は30分
    add_record(session, user["id"], category_id, "2026-12-01T14:30:00")

    body = summary(client, auth_headers)

    assert body["today_minutes"] == 30
    assert body["range_total_minutes"] == 60
    assert body["streak_days"] == 2


def test_counts_each_day_of_long_record_as_studied(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    # 日本の 11/29 21:00 から 12/1 3:00 まで（30時間）。3日にまたがる
    add_record(session, user["id"], category_id, "2026-11-29T12:00:00", 30 * 3600)

    body = summary(client, auth_headers)

    # 12/2（今日）はまだでも、12/1 まで続いている
    assert body["streak_days"] == 3
    assert body["range_total_minutes"] == 30 * 60


def test_excludes_running_record(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    add_record(session, user["id"], category_id, "2026-12-02T00:00:00", None)

    body = summary(client, auth_headers)

    assert (body["today_minutes"], body["streak_days"]) == (0, 0)


def test_excludes_records_of_another_user(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    category_id: int,
    other_auth_headers: Headers,
) -> None:
    add_record(session, user["id"], category_id, "2026-12-02T00:00:00")

    body = summary(client, other_auth_headers)

    assert (body["today_minutes"], body["streak_days"]) == (0, 0)


@pytest.mark.parametrize(
    "query", ["?from=2025-12-01&to=2026-12-02", "?from=2026-12-03"]
)
def test_rejects_invalid_period(
    client: TestClient, auth_headers: Headers, query: str
) -> None:
    response = client.get(f"/stats/summary{query}", headers=auth_headers)

    assert response.status_code == 422


def test_rejects_request_without_token(client: TestClient) -> None:
    assert client.get("/stats/summary").status_code == 401
