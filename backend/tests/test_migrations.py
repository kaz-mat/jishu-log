import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import DateTime, inspect

from app.config import get_settings
from app.db import get_engine
from tests.conftest import ALEMBIC_INI


def test_runs_against_test_database() -> None:
    settings = get_settings()

    assert settings.database_url == settings.test_database_url


def test_test_database_is_migrated() -> None:
    assert inspect(get_engine()).has_table("alembic_version")


@pytest.mark.parametrize(
    ("table", "column"),
    [
        ("users", "created_at"),
        ("categories", "created_at"),
        ("categories", "updated_at"),
        ("study_sessions", "started_at"),
        ("study_sessions", "ended_at"),
        ("study_sessions", "created_at"),
        ("study_sessions", "updated_at"),
    ],
)
def test_datetime_columns_are_timestamptz(table: str, column: str) -> None:
    columns = {c["name"]: c for c in inspect(get_engine()).get_columns(table)}

    column_type = columns[column]["type"]
    assert isinstance(column_type, DateTime)
    assert column_type.timezone


def test_migrations_match_models() -> None:
    # モデルを変えてマイグレーションを作り忘れると、ここで失敗する
    command.check(Config(ALEMBIC_INI))
