from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.models import Category

Headers = dict[str, str]


def create(client: TestClient, headers: Headers, **body: Any) -> Any:
    return client.post("/categories", json=body, headers=headers)


def test_creates_category_with_defaults(
    client: TestClient, auth_headers: Headers
) -> None:
    response = create(client, auth_headers, name="Statistics")

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {
        "id",
        "name",
        "description",
        "color",
        "is_archived",
        "created_at",
        "updated_at",
    }
    assert body["name"] == "Statistics"
    assert body["description"] is None
    assert body["color"] == "#94A3B8"
    assert body["is_archived"] is False
    assert body["created_at"].endswith("Z")
    assert body["updated_at"].endswith("Z")


def test_normalizes_name_and_color(client: TestClient, auth_headers: Headers) -> None:
    response = create(
        client,
        auth_headers,
        name="  Economics  ",
        description="ミクロ経済学を学習中",
        color="#a78bfa",
    )

    body = response.json()
    assert body["name"] == "Economics"
    assert body["description"] == "ミクロ経済学を学習中"
    assert body["color"] == "#A78BFA"


def test_assigns_current_user_as_owner(
    client: TestClient, session: Session, user: dict[str, Any], auth_headers: Headers
) -> None:
    create(client, auth_headers, name="Statistics", user_id=user["id"] + 999)

    assert session.exec(select(Category)).one().user_id == user["id"]


@pytest.mark.parametrize("name", ["Statistics", "  Statistics "])
def test_rejects_same_name(
    client: TestClient, auth_headers: Headers, name: str
) -> None:
    create(client, auth_headers, name="Statistics")

    response = create(client, auth_headers, name=name)

    assert response.status_code == 409


def test_rejects_name_of_archived_category(
    client: TestClient, session: Session, auth_headers: Headers
) -> None:
    create(client, auth_headers, name="Statistics")
    session.exec(select(Category)).one().is_archived = True
    session.commit()

    response = create(client, auth_headers, name="Statistics")

    assert response.status_code == 409


def test_allows_same_name_for_different_case_or_user(
    client: TestClient, auth_headers: Headers, other_auth_headers: Headers
) -> None:
    create(client, auth_headers, name="Math")

    assert create(client, auth_headers, name="math").status_code == 201
    assert create(client, other_auth_headers, name="Math").status_code == 201


@pytest.mark.parametrize(
    "color", ["red", "#FFF", "#GGGGGG", "4F8EF7", "#4F8EF7FF", "", None]
)
def test_rejects_invalid_color(
    client: TestClient, auth_headers: Headers, color: str | None
) -> None:
    response = create(client, auth_headers, name="Statistics", color=color)

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("name", "status"),
    [
        ("a" * 50, 201),
        (f"  {'a' * 50}  ", 201),
        ("a" * 51, 422),
        ("", 422),
        ("　 ", 422),
    ],
)
def test_checks_name_length(
    client: TestClient, auth_headers: Headers, name: str, status: int
) -> None:
    assert create(client, auth_headers, name=name).status_code == status


@pytest.mark.parametrize(("length", "status"), [(1000, 201), (1001, 422)])
def test_checks_description_length(
    client: TestClient, auth_headers: Headers, length: int, status: int
) -> None:
    response = create(client, auth_headers, name="a", description="a" * length)

    assert response.status_code == status


def test_rejects_missing_name(client: TestClient, auth_headers: Headers) -> None:
    assert create(client, auth_headers).status_code == 422


def test_rejects_request_without_token(client: TestClient) -> None:
    assert create(client, {}, name="Statistics").status_code == 401
