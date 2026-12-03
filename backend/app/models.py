from datetime import UTC, datetime

from sqlalchemy import Column, DateTime
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(UTC)


class User(SQLModel, table=True):
    # 既定の "user" は PostgreSQL の予約語なので、名前を指定する。
    # 文字列の指定は SQLModel の型定義と合わないため、型チェックの指摘を無視する
    __tablename__ = "users"  # pyright: ignore[reportAssignmentType]

    id: int | None = Field(default=None, primary_key=True)
    # 小文字にそろえてから保存する
    email: str = Field(unique=True)
    password_hash: str
    timezone: str
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
