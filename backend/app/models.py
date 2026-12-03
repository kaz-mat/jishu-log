from datetime import UTC, datetime

from sqlalchemy import Column, DateTime, UniqueConstraint
from sqlmodel import Field, SQLModel

DEFAULT_CATEGORY_COLOR = "#94A3B8"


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


class Category(SQLModel, table=True):
    __tablename__ = "categories"  # pyright: ignore[reportAssignmentType]
    __table_args__ = (UniqueConstraint("user_id", "name"),)

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    name: str = Field(max_length=50)
    description: str | None = Field(default=None, max_length=1000)
    color: str = Field(default=DEFAULT_CATEGORY_COLOR, max_length=7)
    is_archived: bool = False
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=utc_now,
        # 行を更新するたびに、現在の時刻を入れ直す
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=utc_now),
    )
