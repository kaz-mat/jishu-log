from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool
from sqlmodel import SQLModel

import app.models  # noqa: F401  テーブルの定義を metadata に登録する
from app.config import get_settings

config = context.config

if config.config_file_name is not None:
    # テストから呼ぶときに、既存のロガーを無効にしない
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# autogenerate の比較対象。モデルは app/models.py に定義する
target_metadata = SQLModel.metadata


def run_migrations_offline() -> None:
    """DB に接続せず、実行する SQL を出力する。"""
    context.configure(
        url=get_settings().database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """DB に接続してマイグレーションを実行する。"""
    engine = create_engine(get_settings().database_url, poolclass=pool.NullPool)

    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
