from typing import Any

import pytest
from fastapi.testclient import TestClient

Headers = dict[str, str]
Category = dict[str, Any]


def create(client: TestClient, headers: Headers, name: str) -> Category:
    return client.post("/categories", json={"name": name}, headers=headers).json()


def listed(client: TestClient, headers: Headers) -> list[Category]:
    return client.get("/categories?include_archived=true", headers=headers).json()


@pytest.fixture
def category(client: TestClient, auth_headers: Headers) -> Category:
    return create(client, auth_headers, "Statistics")


def test_deletes_category(
    client: TestClient, auth_headers: Headers, category: Category
) -> None:
    other = create(client, auth_headers, "Economics")

    response = client.delete(f"/categories/{category['id']}", headers=auth_headers)

    assert response.status_code == 204
    assert response.content == b""
    assert listed(client, auth_headers) == [other]


def test_deletes_archived_category(
    client: TestClient, auth_headers: Headers, category: Category
) -> None:
    url = f"/categories/{category['id']}"
    client.patch(url, json={"is_archived": True}, headers=auth_headers)

    assert client.delete(url, headers=auth_headers).status_code == 204


def test_allows_reusing_deleted_name(
    client: TestClient, auth_headers: Headers, category: Category
) -> None:
    client.delete(f"/categories/{category['id']}", headers=auth_headers)

    assert create(client, auth_headers, "Statistics")["id"] != category["id"]


def test_returns_404_for_deleted_category(
    client: TestClient, auth_headers: Headers, category: Category
) -> None:
    url = f"/categories/{category['id']}"
    client.delete(url, headers=auth_headers)

    assert client.delete(url, headers=auth_headers).status_code == 404


def test_hides_category_of_another_user(
    client: TestClient,
    auth_headers: Headers,
    other_auth_headers: Headers,
    category: Category,
) -> None:
    response = client.delete(
        f"/categories/{category['id']}", headers=other_auth_headers
    )

    assert response.status_code == 404
    assert listed(client, auth_headers) == [category]


def test_rejects_request_without_token(
    client: TestClient, auth_headers: Headers, category: Category
) -> None:
    response = client.delete(f"/categories/{category['id']}")

    assert response.status_code == 401
    assert listed(client, auth_headers) == [category]


def add_record(
    client: TestClient, headers: Headers, category: Category, *, running: bool
) -> None:
    body = {"category_id": category["id"]}
    assert client.post("/sessions/start", json=body, headers=headers).is_success
    if not running:
        assert client.post("/sessions/stop", headers=headers).is_success


@pytest.mark.parametrize("running", [False, True])
def test_rejects_deleting_category_with_record(
    client: TestClient, auth_headers: Headers, category: Category, running: bool
) -> None:
    add_record(client, auth_headers, category, running=running)

    response = client.delete(f"/categories/{category['id']}", headers=auth_headers)

    assert response.status_code == 409
    assert response.json()["code"] == "category_has_sessions"
    assert listed(client, auth_headers) == [category]


def test_allows_archiving_category_after_rejection(
    client: TestClient, auth_headers: Headers, category: Category
) -> None:
    add_record(client, auth_headers, category, running=False)
    url = f"/categories/{category['id']}"
    assert client.delete(url, headers=auth_headers).status_code == 409

    response = client.patch(url, json={"is_archived": True}, headers=auth_headers)

    assert response.status_code == 200


def test_deletes_category_when_only_others_have_records(
    client: TestClient, auth_headers: Headers, category: Category
) -> None:
    used = create(client, auth_headers, "Economics")
    add_record(client, auth_headers, used, running=False)

    response = client.delete(f"/categories/{category['id']}", headers=auth_headers)

    assert response.status_code == 204


def test_hides_used_category_of_another_user(
    client: TestClient,
    auth_headers: Headers,
    other_auth_headers: Headers,
    category: Category,
) -> None:
    add_record(client, auth_headers, category, running=False)

    response = client.delete(
        f"/categories/{category['id']}", headers=other_auth_headers
    )

    # 記録があることも知らせず、404 にする
    assert response.status_code == 404
