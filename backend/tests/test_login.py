from datetime import timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings

EMAIL = "user@example.com"
PASSWORD = "password123"


@pytest.fixture
def user_id(client: TestClient) -> int:
    body = {"email": EMAIL, "password": PASSWORD, "timezone": "Asia/Tokyo"}
    return client.post("/auth/register", json=body).json()["id"]


@pytest.mark.parametrize("username", [EMAIL, "User@Example.COM"])
def test_returns_token(client: TestClient, user_id: int, username: str) -> None:
    response = client.post(
        "/auth/login", data={"username": username, "password": PASSWORD}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    claims = jwt.decode(
        body["access_token"], get_settings().jwt_secret, algorithms=["HS256"]
    )
    assert claims["sub"] == str(user_id)
    assert claims["exp"] - claims["iat"] == timedelta(days=7).total_seconds()


@pytest.mark.usefixtures("user_id")
@pytest.mark.parametrize(
    ("username", "password"),
    [(EMAIL, "wrong-password"), ("nobody@example.com", PASSWORD)],
)
def test_rejects_wrong_credentials(
    client: TestClient, username: str, password: str
) -> None:
    response = client.post(
        "/auth/login", data={"username": username, "password": password}
    )

    assert response.status_code == 401
    # 未登録とパスワード違いを区別できない応答にする
    assert response.json() == {
        "code": "invalid_credentials",
        "detail": "Incorrect email or password",
    }
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("missing", ["username", "password"])
def test_rejects_missing_field(client: TestClient, missing: str) -> None:
    form = {"username": EMAIL, "password": PASSWORD}
    del form[missing]

    response = client.post("/auth/login", data=form)

    assert response.status_code == 422
