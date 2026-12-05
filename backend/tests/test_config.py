import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsConfigDict

from app.config import Settings

DATABASE_URL = "postgresql+psycopg://u:p@localhost/db"
JWT_SECRET = "x" * 32


class IsolatedSettings(Settings):
    # 開発用の .env の影響を受けないようにする
    model_config = SettingsConfigDict(env_file=None)


@pytest.fixture(autouse=True)
def env(monkeypatch: pytest.MonkeyPatch) -> None:
    """必須の設定がそろった状態にして、テストごとに1つだけ崩す。"""
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)
    monkeypatch.setenv("JWT_SECRET", JWT_SECRET)


def test_reads_settings_from_env() -> None:
    settings = IsolatedSettings()

    assert settings.database_url == DATABASE_URL
    assert settings.jwt_secret == JWT_SECRET


def test_fails_without_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError):
        IsolatedSettings()


def test_fails_with_empty_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "")

    with pytest.raises(ValidationError):
        IsolatedSettings()


def test_fails_without_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("JWT_SECRET")

    with pytest.raises(ValidationError):
        IsolatedSettings()


def test_fails_with_short_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "x" * 31)

    with pytest.raises(ValidationError):
        IsolatedSettings()


def test_allows_vite_dev_server_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CORS_ORIGINS", raising=False)

    assert IsolatedSettings().cors_origins == ["http://localhost:5173"]


def test_reads_cors_origins_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    # list の設定は、JSON の配列で指定する
    monkeypatch.setenv("CORS_ORIGINS", '["https://app.example.com"]')

    assert IsolatedSettings().cors_origins == ["https://app.example.com"]
