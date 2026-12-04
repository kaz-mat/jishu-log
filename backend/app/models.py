from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Index,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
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


class StudySession(SQLModel, table=True):
    """学習記録。ended_at が空の行は計測中。"""

    __tablename__ = "study_sessions"  # pyright: ignore[reportAssignmentType]
    __table_args__ = (
        # 計測中の行だけを対象にするので、終了した記録は何件でも持てる
        Index(
            "ix_study_sessions_one_running_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
        # ended_at が空の行は、比較の結果が不明になるので拒否されない
        CheckConstraint(
            "ended_at > started_at", name="ck_study_sessions_ended_after_started"
        ),
        # 同じユーザーで時間の範囲が重なる行を拒否する（btree_gist が必要）。
        # 範囲は終了を含まず、ended_at が空なら上限がない。
        # 自動生成はこの制約を比較しないので、変えるときはマイグレーションも手で書く
        ExcludeConstraint(
            ("user_id", "="),
            (text("tstzrange(started_at, ended_at)"), "&&"),
            name="ex_study_sessions_no_overlap",
            using="gist",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    category_id: int = Field(foreign_key="categories.id")
    started_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )
    ended_at: datetime | None = Field(
        default=None, sa_column=Column(DateTime(timezone=True))
    )
    note: str | None = Field(default=None, max_length=1000)
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, onupdate=utc_now),
    )
