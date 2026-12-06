"""学習記録の集計。"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import Date, DateTime, Numeric, cast, column, func, true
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
    """first から last までの合計を、日とカテゴリごとに、日、カテゴリの登録順で返す。

    日をまたぐ記録は、その地域の0時で分けて、各日の分をその日に数える。
    """
    started_at = col(StudySession.started_at)
    ended_at = col(StudySession.ended_at)
    one_day = timedelta(days=1)

    # 記録が触れる日（その地域の日付）を、期間の中だけ並べる。
    # 期間より前に始まった記録も、期間に入る分は数えるため、記録ごとに日を並べる
    # generate_series は日付を1行ずつ返す関数。LATERAL で、記録ごとに呼び出せる
    local_start = cast(func.timezone(timezone, started_at), Date)
    local_end = cast(func.timezone(timezone, ended_at), Date)
    days = (
        func.generate_series(
            cast(func.greatest(local_start, first), DateTime),
            cast(func.least(local_end, last), DateTime),
            one_day,
            type_=DateTime,
        )
        .table_valued(column("day", DateTime))
        .render_derived(name="days")
        .lateral("days")
    )

    # その日の0時から翌日の0時まで（夏時間の日は23時間や25時間になる）
    day_start = func.timezone(timezone, days.c.day)
    day_end = func.timezone(timezone, days.c.day + one_day)
    # 記録とその日の重なりの秒数
    overlap = func.extract(
        "epoch", func.least(ended_at, day_end) - func.greatest(started_at, day_start)
    )

    statement = (
        select(
            cast(days.c.day, Date),
            Category,
            func.sum(cast(overlap, Numeric(asdecimal=True))),
        )
        .select_from(StudySession)
        .join(days, true())
        .join(Category, col(Category.id) == StudySession.category_id)
        .where(
            StudySession.user_id == user_id,
            ended_at.is_not(None),
            # 0時ちょうどに終わった記録は、翌日には数えない
            overlap > 0,
        )
        .group_by(days.c.day, col(Category.id))
        .order_by(days.c.day, col(Category.id))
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
