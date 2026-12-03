from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import make_url
from sqlmodel import Session

from app.config import get_settings
from app.db import get_engine, get_session
from app.main import app

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"
EMAIL = "user@example.com"
PASSWORD = "password123"


@pytest.fixture(scope="session", autouse=True)
def test_database() -> Iterator[None]:
    """テスト全体の接続先をテスト用の DB にして、マイグレーションを当てる。"""
    settings = get_settings()
    url = settings.test_database_url
    if not url:
        pytest.exit("TEST_DATABASE_URL が設定されていません", returncode=1)
    # 開発用の DB をテストで書き換えないようにする
    if settings.database_url and (
        make_url(url).database == make_url(settings.database_url).database
    ):
        pytest.exit("TEST_DATABASE_URL が開発用の DB と同じです", returncode=1)

    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("DATABASE_URL", url)
        get_settings.cache_clear()
        get_engine.cache_clear()
        command.upgrade(Config(ALEMBIC_INI), "head")
        yield
        get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture
def session() -> Iterator[Session]:
    """テストが書き込んだデータを、テストの終了時に取り消すセッション。"""
    with get_engine().connect() as connection:
        transaction = connection.begin()
        # テスト内の commit は SAVEPOINT の確定になり、外側の rollback で取り消せる
        with Session(bind=connection, join_transaction_mode="create_savepoint") as s:
            yield s
        transaction.rollback()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    """API がテスト用のセッションを使うクライアント。書き込みは終了時に取り消される。"""
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def register(client: TestClient, email: str) -> dict[str, Any]:
    body = {"email": email, "password": PASSWORD, "timezone": "Asia/Tokyo"}
    return client.post("/auth/register", json=body).json()


def login(client: TestClient, email: str) -> str:
    form = {"username": email, "password": PASSWORD}
    return client.post("/auth/login", data=form).json()["access_token"]


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user(client: TestClient) -> dict[str, Any]:
    return register(client, EMAIL)


@pytest.fixture
def token(client: TestClient, user: dict[str, Any]) -> str:
    return login(client, EMAIL)


@pytest.fixture
def auth_headers(token: str) -> dict[str, str]:
    return bearer(token)


@pytest.fixture
def other_auth_headers(client: TestClient) -> dict[str, str]:
    """他人のデータを確認するための、2人目のユーザー。"""
    register(client, "other@example.com")
    return bearer(login(client, "other@example.com"))
