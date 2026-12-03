from typing import Any

import pytest
from fastapi.testclient import TestClient

Headers = dict[str, str]
Category = dict[str, Any]


def create(client: TestClient, headers: Headers, name: str) -> Category:
    body = {"name": name, "description": "元の説明", "color": "#4F8EF7"}
    return client.post("/categories", json=body, headers=headers).json()


def listed(client: TestClient, headers: Headers) -> list[Category]:
    return client.get("/categories?include_archived=true", headers=headers).json()


@pytest.fixture
def category(client: TestClient, auth_headers: Headers) -> Category:
    return create(client, auth_headers, "Statistics")


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"name": "  Economics "}, {"name": "Economics"}),
        ({"description": "新しい説明"}, {"description": "新しい説明"}),
        ({"description": None}, {"description": None}),
        ({"color": "#a78bfa"}, {"color": "#A78BFA"}),
        ({"is_archived": True}, {"is_archived": True}),
        # 自分の今の名前を送っても、同名の扱いにしない
        ({"name": "Statistics", "color": "#000000"}, {"color": "#000000"}),
    ],
)
def test_updates_only_sent_fields(
    client: TestClient,
    auth_headers: Headers,
    category: Category,
    body: dict[str, Any],
    expected: dict[str, Any],
) -> None:
    response = client.patch(
        f"/categories/{category['id']}", json=body, headers=auth_headers
    )

    assert response.status_code == 200
    updated = response.json()
    changed = expected | {"updated_at": updated["updated_at"]}
    assert updated == category | changed
    assert updated["updated_at"] > category["updated_at"]
    assert listed(client, auth_headers) == [updated]


@pytest.mark.parametrize("body", [{}, {"user_id": 999, "id": 999, "unknown": 1}])
def test_changes_nothing_without_known_fields(
    client: TestClient,
    auth_headers: Headers,
    category: Category,
    body: dict[str, Any],
) -> None:
    response = client.patch(
        f"/categories/{category['id']}", json=body, headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json() == category


def test_restores_archived_category(
    client: TestClient, auth_headers: Headers, category: Category
) -> None:
    url = f"/categories/{category['id']}"
    client.patch(url, json={"is_archived": True}, headers=auth_headers)

    response = client.patch(url, json={"is_archived": False}, headers=auth_headers)

    assert response.json()["is_archived"] is False


def test_rejects_name_of_another_category(
    client: TestClient, auth_headers: Headers, category: Category
) -> None:
    other = create(client, auth_headers, "Economics")

    response = client.patch(
        f"/categories/{other['id']}", json={"name": "Statistics"}, headers=auth_headers
    )

    assert response.status_code == 409
    assert listed(client, auth_headers) == [category, other]


@pytest.mark.parametrize(
    "body",
    [
        {"name": None},
        {"color": None},
        {"is_archived": None},
        {"name": "   "},
        {"name": "a" * 51},
        {"color": "red"},
        {"description": "a" * 1001},
        {"is_archived": "maybe"},
    ],
)
def test_rejects_invalid_value(
    client: TestClient,
    auth_headers: Headers,
    category: Category,
    body: dict[str, Any],
) -> None:
    response = client.patch(
        f"/categories/{category['id']}", json=body, headers=auth_headers
    )

    assert response.status_code == 422
    assert listed(client, auth_headers) == [category]


def test_hides_category_of_another_user(
    client: TestClient,
    auth_headers: Headers,
    other_auth_headers: Headers,
    category: Category,
) -> None:
    body = {"name": "Taken"}

    others = client.patch(
        f"/categories/{category['id']}", json=body, headers=other_auth_headers
    )
    missing = client.patch(
        f"/categories/{category['id'] + 999}", json=body, headers=other_auth_headers
    )

    assert others.status_code == missing.status_code == 404
    # 他人のカテゴリと、存在しないカテゴリを区別できないようにする
    assert others.json() == missing.json()
    assert listed(client, auth_headers) == [category]


@pytest.mark.parametrize("category_id", [0, -1, 2**31, 2**63])
def test_returns_404_for_out_of_range_id(
    client: TestClient, auth_headers: Headers, category_id: int
) -> None:
    response = client.patch(f"/categories/{category_id}", json={}, headers=auth_headers)

    assert response.status_code == 404


def test_rejects_non_integer_id(client: TestClient, auth_headers: Headers) -> None:
    response = client.patch("/categories/abc", json={}, headers=auth_headers)

    assert response.status_code == 422


def test_rejects_request_without_token(client: TestClient, category: Category) -> None:
    response = client.patch(f"/categories/{category['id']}", json={})

    assert response.status_code == 401
