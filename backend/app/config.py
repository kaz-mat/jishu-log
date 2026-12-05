from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    # 必須。既定値の空文字も検証するので、未設定なら起動時に失敗する
    database_url: str = Field(default="", min_length=1, validate_default=True)
    # JWT の署名に使う鍵。短い鍵は推測されやすいので32文字以上にする
    jwt_secret: str = Field(default="", min_length=32, validate_default=True)
    # テストを実行するときだけ必要
    test_database_url: str | None = None
    # API の呼び出しを許可する画面のアドレス。既定は Vite の開発サーバー
    cors_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
