from sqlalchemy import inspect

from app.config import get_settings
from app.db import get_engine


def test_runs_against_test_database() -> None:
    settings = get_settings()

    assert settings.database_url == settings.test_database_url


def test_test_database_is_migrated() -> None:
    assert inspect(get_engine()).has_table("alembic_version")
