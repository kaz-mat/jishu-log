from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app import periods
from tests.test_stats_daily import add_record, create_category

Headers = dict[str, str]


@pytest.fixture
def category_id(client: TestClient, auth_headers: Headers) -> int:
    return create_category(client, auth_headers, "Statistics")


@pytest.fixture
def economics_id(client: TestClient, auth_headers: Headers, category_id: int) -> int:
    # category_id を先に作り、登録順を Statistics、Economics にする
    return create_category(client, auth_headers, "Economics", "#A78BFA")


def by_category(
    client: TestClient,
    headers: Headers,
    query: str = "?from=2026-11-26&to=2026-12-02",
) -> Any:
    response = client.get(f"/stats/by-category{query}", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_returns_totals_and_ratios_in_descending_order(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    economics_id: int,
) -> None:
    add_record(session, user["id"], economics_id, "2026-11-26T00:00:00", 152 * 60)
    add_record(session, user["id"], category_id, "2026-11-27T00:00:00", 100 * 60)
    add_record(session, user["id"], category_id, "2026-12-02T00:00:00", 120 * 60)

    body = by_category(client, auth_headers)

    assert body == {
        "total_minutes": 372,
        "categories": [
            {
                "category_id": category_id,
                "name": "Statistics",
                "color": "#4F8EF7",
                "minutes": 220,
                "ratio": 0.59,
            },
            {
                "category_id": economics_id,
                "name": "Economics",
                "color": "#A78BFA",
                "minutes": 152,
                "ratio": 0.41,
            },
        ],
    }


def test_orders_same_totals_by_registration(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    economics_id: int,
) -> None:
    add_record(session, user["id"], economics_id, "2026-11-26T00:00:00")
    add_record(session, user["id"], category_id, "2026-11-27T00:00:00")

    categories = by_category(client, auth_headers)["categories"]

    assert [c["category_id"] for c in categories] == [category_id, economics_id]


def test_rounds_ratio_half_up(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    economics_id: int,
) -> None:
    # 7/8 = 0.875、1/8 = 0.125
    add_record(session, user["id"], category_id, "2026-11-26T00:00:00", 7 * 600)
    add_record(session, user["id"], economics_id, "2026-11-27T00:00:00", 600)

    categories = by_category(client, auth_headers)["categories"]

    assert [c["ratio"] for c in categories] == [0.88, 0.13]


def test_adds_seconds_over_period_before_converting_to_minutes(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    economics_id: int,
) -> None:
    # 日ごとには1分未満でも、期間の合計が1分以上なら内訳に出す
    add_record(session, user["id"], category_id, "2026-11-26T00:00:00", 40)
    add_record(session, user["id"], category_id, "2026-11-27T00:00:00", 40)
    add_record(session, user["id"], economics_id, "2026-11-28T00:00:00", 50)

    body = by_category(client, auth_headers)

    # 合計は130秒。1分未満のカテゴリは内訳に出さないが、割合の分母には入る
    assert body["total_minutes"] == 2
    assert [
        (c["category_id"], c["minutes"], c["ratio"]) for c in body["categories"]
    ] == [(category_id, 1, 0.62)]


def test_counts_only_finished_records_in_period(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    # 日本の 11/25、11/26、12/3
    add_record(session, user["id"], category_id, "2026-11-25T00:00:00")
    add_record(session, user["id"], category_id, "2026-11-25T15:00:00", 600)
    add_record(session, user["id"], category_id, "2026-12-02T15:00:00")
    add_record(session, user["id"], category_id, "2026-12-03T00:00:00", None)
    body = {"is_archived": True}
    client.patch(f"/categories/{category_id}", json=body, headers=auth_headers)

    assert by_category(client, auth_headers)["total_minutes"] == 10


def test_counts_only_part_of_record_inside_period(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
) -> None:
    # 日本の 11/25 23:00 から 11/26 1:00 まで。期間（11/26 から）に入るのは1時間
    add_record(session, user["id"], category_id, "2026-11-25T14:00:00", 2 * 3600)

    body = by_category(client, auth_headers)

    assert body["total_minutes"] == 60
    assert [(c["minutes"], c["ratio"]) for c in body["categories"]] == [(60, 1.0)]


def test_returns_empty_result_without_records_of_own(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    category_id: int,
    other_auth_headers: Headers,
) -> None:
    add_record(session, user["id"], category_id, "2026-11-26T00:00:00")

    body = by_category(client, other_auth_headers)

    assert body == {"total_minutes": 0, "categories": []}


def test_returns_last_7_days_by_default(
    client: TestClient,
    session: Session,
    user: dict[str, Any],
    auth_headers: Headers,
    category_id: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 日本では 12/4。直近7日は 11/28 から
    monkeypatch.setattr(
        periods, "utc_now", lambda: datetime(2026, 12, 3, 15, 30, tzinfo=UTC)
    )
    add_record(session, user["id"], category_id, "2026-11-27T14:00:00")
    add_record(session, user["id"], category_id, "2026-11-27T15:00:00", 600)

    assert by_category(client, auth_headers, "")["total_minutes"] == 10


@pytest.mark.parametrize(
    "query", ["?from=2025-11-30&to=2026-12-01", "?from=2026-12-02&to=2026-12-01"]
)
def test_rejects_invalid_period(
    client: TestClient, auth_headers: Headers, query: str
) -> None:
    response = client.get(f"/stats/by-category{query}", headers=auth_headers)

    assert response.status_code == 422


def test_rejects_request_without_token(client: TestClient) -> None:
    assert client.get("/stats/by-category").status_code == 401
