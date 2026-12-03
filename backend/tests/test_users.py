from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import get_settings
from app.models import User

EMAIL = "user@example.com"
PASSWORD = "password123"


@pytest.fixture
def user(client: TestClient) -> dict[str, Any]:
    body = {"email": EMAIL, "password": PASSWORD, "timezone": "Asia/Tokyo"}
    return client.post("/auth/register", json=body).json()


@pytest.fixture
def token(client: TestClient, user: dict[str, Any]) -> str:
    form = {"username": EMAIL, "password": PASSWORD}
    return client.post("/auth/login", data=form).json()["access_token"]


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def make_token(claims: dict[str, Any], key: str | None = None) -> str:
    return jwt.encode(claims, key or get_settings().jwt_secret, algorithm="HS256")


def in_one_hour() -> datetime:
    return datetime.now(UTC) + timedelta(hours=1)


def test_returns_current_user(
    client: TestClient, user: dict[str, Any], token: str
) -> None:
    response = client.get("/users/me", headers=bearer(token))

    assert response.status_code == 200
    assert response.json() == user


@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Basic abc"}, {"Authorization": "Bearer not-a-token"}],
)
def test_rejects_missing_or_malformed_token(
    client: TestClient, headers: dict[str, str]
) -> None:
    response = client.get("/users/me", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_rejects_token_signed_with_another_key(
    client: TestClient, user: dict[str, Any]
) -> None:
    forged = make_token({"sub": str(user["id"]), "exp": in_one_hour()}, key="y" * 32)

    response = client.get("/users/me", headers=bearer(forged))

    assert response.status_code == 401


def test_rejects_expired_token(client: TestClient, user: dict[str, Any]) -> None:
    expired = datetime.now(UTC) - timedelta(seconds=1)
    token = make_token({"sub": str(user["id"]), "exp": expired})

    response = client.get("/users/me", headers=bearer(token))

    assert response.status_code == 401


@pytest.mark.parametrize(
    "claims", [{"sub": "1"}, {"exp": 4102444800}, {"sub": "abc", "exp": 4102444800}]
)
def test_rejects_token_with_invalid_claims(
    client: TestClient, claims: dict[str, Any]
) -> None:
    response = client.get("/users/me", headers=bearer(make_token(claims)))

    assert response.status_code == 401


def test_rejects_token_of_deleted_user(
    client: TestClient, session: Session, user: dict[str, Any], token: str
) -> None:
    session.delete(session.get_one(User, user["id"]))
    session.commit()

    response = client.get("/users/me", headers=bearer(token))

    assert response.status_code == 401


def test_updates_timezone(client: TestClient, user: dict[str, Any], token: str) -> None:
    body = {"timezone": "America/New_York"}

    response = client.patch("/users/me", json=body, headers=bearer(token))

    assert response.status_code == 200
    assert response.json() == user | body
    assert client.get("/users/me", headers=bearer(token)).json() == user | body


def test_ignores_other_fields(
    client: TestClient, user: dict[str, Any], token: str
) -> None:
    body = {"timezone": "UTC", "email": "other@example.com", "id": 999}

    response = client.patch("/users/me", json=body, headers=bearer(token))

    assert response.json() == user | {"timezone": "UTC"}


@pytest.mark.parametrize(
    "body",
    [{"timezone": "Asia/Nowhere"}, {"timezone": "asia/tokyo"}, {"timezone": None}, {}],
)
def test_rejects_invalid_timezone(
    client: TestClient, token: str, body: dict[str, str | None]
) -> None:
    response = client.patch("/users/me", json=body, headers=bearer(token))

    assert response.status_code == 422
    current = client.get("/users/me", headers=bearer(token)).json()
    assert current["timezone"] == "Asia/Tokyo"


def test_rejects_update_without_token(client: TestClient) -> None:
    response = client.patch("/users/me", json={"timezone": "UTC"})

    assert response.status_code == 401


def test_register_login_and_read_me(client: TestClient) -> None:
    body = {"email": "new@example.com", "password": PASSWORD, "timezone": "UTC"}
    registered = client.post("/auth/register", json=body)
    form = {"username": body["email"], "password": PASSWORD}
    token = client.post("/auth/login", data=form).json()["access_token"]

    response = client.get("/users/me", headers=bearer(token))

    assert response.status_code == 200
    assert response.json() == registered.json()
