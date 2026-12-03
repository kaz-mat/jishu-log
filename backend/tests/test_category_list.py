import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.models import Category

Headers = dict[str, str]


def create(client: TestClient, headers: Headers, name: str) -> None:
    client.post("/categories", json={"name": name}, headers=headers)


def archive(session: Session, name: str) -> None:
    session.exec(select(Category).where(Category.name == name)).one().is_archived = True
    session.commit()


def names(client: TestClient, headers: Headers, query: str = "") -> list[str]:
    response = client.get(f"/categories{query}", headers=headers)
    assert response.status_code == 200
    return [category["name"] for category in response.json()]


def test_returns_empty_list(client: TestClient, auth_headers: Headers) -> None:
    assert names(client, auth_headers) == []


def test_returns_categories_in_registration_order(
    client: TestClient, session: Session, auth_headers: Headers
) -> None:
    for name in ["Statistics", "Economics", "Algebra"]:
        create(client, auth_headers, name)
    # 更新すると DB が返す順番が変わることがあるので、並び替えを確認できる
    archive(session, "Statistics")

    result = names(client, auth_headers, "?include_archived=true")

    assert result == ["Statistics", "Economics", "Algebra"]


def test_returns_same_shape_as_creation(
    client: TestClient, auth_headers: Headers
) -> None:
    created = client.post(
        "/categories", json={"name": "Statistics"}, headers=auth_headers
    )

    response = client.get("/categories", headers=auth_headers)

    assert response.json() == [created.json()]


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("", ["Economics"]),
        ("?include_archived=false", ["Economics"]),
        ("?include_archived=true", ["Statistics", "Economics"]),
    ],
)
def test_filters_archived_categories(
    client: TestClient,
    session: Session,
    auth_headers: Headers,
    query: str,
    expected: list[str],
) -> None:
    create(client, auth_headers, "Statistics")
    create(client, auth_headers, "Economics")
    archive(session, "Statistics")

    assert names(client, auth_headers, query) == expected


def test_returns_only_own_categories(
    client: TestClient, auth_headers: Headers, other_auth_headers: Headers
) -> None:
    create(client, auth_headers, "Mine")
    create(client, other_auth_headers, "Theirs")

    assert names(client, auth_headers, "?include_archived=true") == ["Mine"]


def test_rejects_invalid_query(client: TestClient, auth_headers: Headers) -> None:
    response = client.get("/categories?include_archived=maybe", headers=auth_headers)

    assert response.status_code == 422


def test_rejects_request_without_token(client: TestClient) -> None:
    assert client.get("/categories").status_code == 401
