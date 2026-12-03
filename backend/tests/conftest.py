from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import make_url
from sqlmodel import Session

from app.config import get_settings
from app.db import get_engine

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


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
