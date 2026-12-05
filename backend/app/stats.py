"""学習記録の集計。"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func
from sqlmodel import Session, col, select

from app.models import Category, StudySession
from app.periods import local_start_date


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
    duration = col(StudySession.ended_at) - col(StudySession.started_at)
    # 内側：終了した記録を1件ずつ、開始した日と長さ（秒）にする
    records = (
        select(
            local_start_date(timezone).label("day"),
            col(StudySession.category_id).label("category_id"),
            func.extract("epoch", duration).label("seconds"),
        )
        .where(StudySession.user_id == user_id, col(StudySession.ended_at).is_not(None))
        .subquery()
    )
    # 外側：期間を日付で絞り込み、日とカテゴリごとに秒を足す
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


def seconds_by_day(totals: list[CategoryTotal]) -> dict[date, Decimal]:
    """カテゴリごとの合計を、日ごとの秒数にまとめる。記録のない日は含まない。"""
    result: defaultdict[date, Decimal] = defaultdict(Decimal)
    for total in totals:
        result[total.day] += total.seconds
    return dict(result)


def count_streak_days(studied: set[date], today: date) -> int:
    """today まで連続して勉強した日数を返す。studied は勉強した日。"""
    # 今日はまだ勉強していなくても、昨日まで続いていれば途切れていない
    day = today if today in studied else today - timedelta(days=1)
    count = 0
    while day in studied:
        count += 1
        day -= timedelta(days=1)
    return count
