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


def test_users_created_at_is_timestamptz() -> None:
    columns = {c["name"]: c for c in inspect(get_engine()).get_columns("users")}

    column_type = columns["created_at"]["type"]
    assert isinstance(column_type, DateTime)
    assert column_type.timezone


def test_migrations_match_models() -> None:
    # モデルを変えてマイグレーションを作り忘れると、ここで失敗する
    command.check(Config(ALEMBIC_INI))
