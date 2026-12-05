from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import EMAIL, PASSWORD, bearer, register

Headers = dict[str, str]

BASE = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


def at(hours: float) -> str:
    return (BASE + timedelta(hours=hours)).isoformat()


def assert_error(response: Any, status: int, code: str) -> None:
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"code", "detail"}
    assert body["code"] == code
    # detail は英語の文章にする
    assert body["detail"] and body["detail"].isascii()


@pytest.fixture
def category_id(client: TestClient, auth_headers: Headers) -> int:
    body = {"name": "Statistics"}
    return client.post("/categories", json=body, headers=auth_headers).json()["id"]


def create_record(
    client: TestClient, headers: Headers, category_id: int, start: float, end: float
) -> Any:
    body = {"category_id": category_id, "started_at": at(start), "ended_at": at(end)}
    return client.post("/sessions", json=body, headers=headers)


def start_timer(client: TestClient, headers: Headers, category_id: int) -> Any:
    body = {"category_id": category_id}
    return client.post("/sessions/start", json=body, headers=headers)


@pytest.mark.parametrize(
    "headers", [{}, {"Authorization": "Basic abc"}, bearer("broken")]
)
def test_not_authenticated(client: TestClient, headers: Headers) -> None:
    response = client.get("/users/me", headers=headers)

    assert_error(response, 401, "not_authenticated")
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_invalid_credentials(client: TestClient) -> None:
    form = {"username": EMAIL, "password": PASSWORD}

    response = client.post("/auth/login", data=form)

    assert_error(response, 401, "invalid_credentials")
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_email_already_registered(client: TestClient) -> None:
    register(client, EMAIL)
    body = {"email": EMAIL, "password": PASSWORD, "timezone": "Asia/Tokyo"}

    response = client.post("/auth/register", json=body)

    assert_error(response, 409, "email_already_registered")


@pytest.mark.parametrize(
    ("path", "code"),
    [
        ("/categories/999999", "category_not_found"),
        ("/sessions/999999", "session_not_found"),
    ],
)
def test_not_found(
    client: TestClient, auth_headers: Headers, path: str, code: str
) -> None:
    assert_error(client.delete(path, headers=auth_headers), 404, code)


@pytest.mark.usefixtures("category_id")
def test_category_name_taken(client: TestClient, auth_headers: Headers) -> None:
    body = {"name": "Statistics"}

    response = client.post("/categories", json=body, headers=auth_headers)

    assert_error(response, 409, "category_name_taken")


def test_category_has_sessions(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    create_record(client, auth_headers, category_id, 0, 1)

    response = client.delete(f"/categories/{category_id}", headers=auth_headers)

    assert_error(response, 409, "category_has_sessions")


def test_timer_already_running(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    start_timer(client, auth_headers, category_id)

    response = start_timer(client, auth_headers, category_id)

    assert_error(response, 409, "timer_already_running")


def test_timer_not_running(client: TestClient, auth_headers: Headers) -> None:
    response = client.post("/sessions/stop", headers=auth_headers)

    assert_error(response, 409, "timer_not_running")


def test_session_overlap(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    create_record(client, auth_headers, category_id, 0, 1)

    response = create_record(client, auth_headers, category_id, 0, 1)

    assert_error(response, 409, "session_overlap")


def test_category_archived(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    body = {"is_archived": True}
    client.patch(f"/categories/{category_id}", json=body, headers=auth_headers)

    response = start_timer(client, auth_headers, category_id)

    assert_error(response, 422, "category_archived")


@pytest.mark.parametrize(
    ("start", "end", "code"),
    [
        (1, 1, "end_not_after_start"),
        (0, 25, "session_too_long"),
        (24 * 365 * 100, 24 * 365 * 100 + 1, "time_in_future"),
    ],
)
def test_invalid_session_time(
    client: TestClient,
    auth_headers: Headers,
    category_id: int,
    start: float,
    end: float,
    code: str,
) -> None:
    response = create_record(client, auth_headers, category_id, start, end)

    assert_error(response, 422, code)


def test_cannot_resume_session(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    record = create_record(client, auth_headers, category_id, 0, 1).json()

    response = client.patch(
        f"/sessions/{record['id']}", json={"ended_at": None}, headers=auth_headers
    )

    assert_error(response, 422, "cannot_resume_session")


@pytest.mark.parametrize(
    ("path", "code"),
    [
        ("/sessions?from=2026-12-02&to=2026-12-01", "invalid_period"),
        ("/stats/daily?from=2026-12-02&to=2026-12-01", "invalid_period"),
        ("/stats/daily?from=2025-01-01&to=2026-12-01", "period_too_long"),
    ],
)
def test_invalid_period(
    client: TestClient, auth_headers: Headers, path: str, code: str
) -> None:
    assert_error(client.get(path, headers=auth_headers), 422, code)


def assert_validation_error(response: Any) -> list[dict[str, Any]]:
    assert response.status_code == 422
    body = response.json()
    assert set(body) == {"code", "detail"}
    assert body["code"] == "validation_error"
    # どの項目の誤りかが分かる、FastAPI の標準の配列
    assert all({"loc", "type", "msg"} <= set(item) for item in body["detail"])
    return body["detail"]


@pytest.mark.parametrize(
    ("method", "path", "body", "loc"),
    [
        ("post", "/categories", {"name": ""}, ["body", "name"]),
        ("get", "/sessions?from=yesterday", None, ["query", "from"]),
        ("delete", "/sessions/abc", None, ["path", "record_id"]),
    ],
)
def test_validation_error(
    client: TestClient,
    auth_headers: Headers,
    method: str,
    path: str,
    body: dict[str, Any] | None,
    loc: list[str],
) -> None:
    response = client.request(method, path, json=body, headers=auth_headers)

    [item] = assert_validation_error(response)
    assert item["loc"] == loc


def test_validation_error_on_login_form(client: TestClient) -> None:
    assert_validation_error(client.post("/auth/login", data={"username": EMAIL}))


def test_validation_error_on_broken_json(client: TestClient) -> None:
    headers = {"Content-Type": "application/json"}

    response = client.post("/auth/register", content="{", headers=headers)

    assert_validation_error(response)


@pytest.mark.parametrize(
    ("path", "body", "message"),
    [
        ("/users/me", {"timezone": "Asia/Nowhere"}, "Unknown time zone"),
        ("/categories/{category_id}", {"name": None}, "null is not allowed"),
        ("/sessions/1", {"started_at": None}, "null is not allowed"),
    ],
)
def test_validation_message_in_english(
    client: TestClient,
    auth_headers: Headers,
    category_id: int,
    path: str,
    body: dict[str, Any],
    message: str,
) -> None:
    # カテゴリの修正は、入力より先に存在を確認するので、実在する id を使う
    url = path.format(category_id=category_id)

    response = client.patch(url, json=body, headers=auth_headers)

    [item] = assert_validation_error(response)
    assert item["msg"] == f"Value error, {message}"
