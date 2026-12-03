from collections.abc import Iterator

import pytest
from sqlmodel import text

from app.config import get_settings
from app.db import get_engine, get_session


@pytest.fixture
def use_test_database(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    url = get_settings().test_database_url
    assert url, "TEST_DATABASE_URL is not set"
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


def test_session_connects_to_database(use_test_database: None) -> None:
    for session in get_session():
        assert session.scalar(text("SELECT 1")) == 1
