"""学習記録の集計。"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import Date, cast, func
from sqlmodel import Session, col, select

from app.models import Category, StudySession


@dataclass
class CategoryTotal:
    """ある日の、あるカテゴリの合計。"""

    day: date
    category_id: int
    name: str
    color: str
    seconds: Decimal


def to_minutes(seconds: Decimal | int) -> int:
    """秒を分にする。端数は切り捨てる。"""
    return int(seconds // 60)


def daily_totals(
    session: Session, user_id: int, timezone: str, first: date, last: date
) -> list[CategoryTotal]:
    """first から last までの合計を、日とカテゴリごとに、日、カテゴリの登録順で返す。"""
    # timezone(zone, t) は t AT TIME ZONE zone と同じで、その地域の日時になる
    local_start = func.timezone(timezone, col(StudySession.started_at))
    duration = col(StudySession.ended_at) - col(StudySession.started_at)
    # 内側：終了した記録を1件ずつ、開始した日と長さ（秒）にする
    records = (
        select(
            cast(local_start, Date).label("day"),
            col(StudySession.category_id).label("category_id"),
            func.extract("epoch", duration).label("seconds"),
        )
        .where(StudySession.user_id == user_id, col(StudySession.ended_at).is_not(None))
        .subquery()
    )
    # 外側：日とカテゴリごとに秒を足す。
    # 期間も上で変換した日付で絞り込み、日付の判定を PostgreSQL にそろえる
    statement = (
        select(records.c.day, Category, func.sum(records.c.seconds))
        .join(Category, col(Category.id) == records.c.category_id)
        .where(records.c.day.between(first, last))
        .group_by(records.c.day, col(Category.id))
        .order_by(records.c.day, col(Category.id))
    )
    totals = []
    for day, category, seconds in session.exec(statement):
        # DB から読んだカテゴリには、必ず id がある
        assert category.id is not None
        totals.append(
            CategoryTotal(day, category.id, category.name, category.color, seconds)
        )
    return totals
