import pytest
from fastapi.testclient import TestClient

from app.config import get_settings

OTHER_ORIGIN = "http://evil.example.com"


@pytest.fixture
def origin() -> str:
    """許可している画面のアドレス。"""
    return get_settings().cors_origins[0]


def preflight(origin: str, method: str) -> dict[str, str]:
    """ブラウザが本来のリクエストの前に送る、事前確認のヘッダー。"""
    return {
        "Origin": origin,
        "Access-Control-Request-Method": method,
        "Access-Control-Request-Headers": "authorization,content-type",
    }


@pytest.mark.parametrize("method", ["GET", "POST", "PATCH", "DELETE"])
def test_allows_preflight_from_frontend(
    client: TestClient, origin: str, method: str
) -> None:
    response = client.options("/categories", headers=preflight(origin, method))

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert method in response.headers["access-control-allow-methods"]
    assert "access-control-allow-credentials" not in response.headers


def test_rejects_preflight_from_other_origin(client: TestClient) -> None:
    response = client.options("/categories", headers=preflight(OTHER_ORIGIN, "GET"))

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_lets_frontend_read_error_response(client: TestClient, origin: str) -> None:
    response = client.get("/categories", headers={"Origin": origin})

    assert response.status_code == 401
    assert response.headers["access-control-allow-origin"] == origin


def test_does_not_allow_other_origin_to_read_response(client: TestClient) -> None:
    response = client.get("/health", headers={"Origin": OTHER_ORIGIN})

    assert "access-control-allow-origin" not in response.headers
