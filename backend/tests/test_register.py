import pytest
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from sqlmodel import Session, select

from app.models import User

VALID_USER = {
    "email": "user@example.com",
    "password": "password123",
    "timezone": "Asia/Tokyo",
}


def test_registers_user(client: TestClient) -> None:
    response = client.post("/auth/register", json=VALID_USER)

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "email", "timezone", "created_at"}
    assert body["email"] == "user@example.com"
    assert body["timezone"] == "Asia/Tokyo"
    assert body["created_at"].endswith("Z")


def test_stores_hashed_password(client: TestClient, session: Session) -> None:
    client.post("/auth/register", json=VALID_USER)

    user = session.exec(select(User)).one()

    assert user.password_hash != VALID_USER["password"]
    assert PasswordHash.recommended().verify(VALID_USER["password"], user.password_hash)


def test_stores_email_in_lowercase(client: TestClient) -> None:
    response = client.post(
        "/auth/register", json=VALID_USER | {"email": "User@Example.COM"}
    )

    assert response.json()["email"] == "user@example.com"


@pytest.mark.parametrize("email", ["user@example.com", "USER@example.com"])
def test_rejects_registered_email(client: TestClient, email: str) -> None:
    client.post("/auth/register", json=VALID_USER)

    response = client.post("/auth/register", json=VALID_USER | {"email": email})

    assert response.status_code == 409


@pytest.mark.parametrize(
    "timezone",
    [
        "Asia/Nowhere",
        "asia/tokyo",
        "localtime",
        "+09:00",
        "",
        # PostgreSQL では略称として扱われ、夏時間が反映されない
        "CET",
        "EET",
        "MET",
        "WET",
    ],
)
def test_rejects_unknown_timezone(client: TestClient, timezone: str) -> None:
    response = client.post("/auth/register", json=VALID_USER | {"timezone": timezone})

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("length", "status"), [(7, 422), (8, 201), (128, 201), (129, 422)]
)
def test_checks_password_length(client: TestClient, length: int, status: int) -> None:
    response = client.post(
        "/auth/register", json=VALID_USER | {"password": "a" * length}
    )

    assert response.status_code == status


def test_rejects_invalid_email(client: TestClient) -> None:
    response = client.post("/auth/register", json=VALID_USER | {"email": "not-email"})

    assert response.status_code == 422


@pytest.mark.parametrize("missing", ["email", "password", "timezone"])
def test_rejects_missing_field(client: TestClient, missing: str) -> None:
    body = {key: value for key, value in VALID_USER.items() if key != missing}

    response = client.post("/auth/register", json=body)

    assert response.status_code == 422
