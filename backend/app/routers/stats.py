from collections import defaultdict
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.dependencies import CurrentUser, SessionDep
from app.errors import (
    ApiError,
    ErrorCode,
    error_response,
    unprocessable_response,
)
from app.periods import resolve_period, today_in
from app.schemas import (
    CategoryMinutes,
    CategoryShare,
    CategoryStats,
    DailyStats,
    DayStats,
    StatsRange,
    SummaryStats,
)
from app.stats import (
    CategoryTotal,
    count_streak_days,
    daily_totals,
    seconds_by_day,
    to_minutes,
)

router = APIRouter(
    prefix="/stats",
    tags=["stats"],
    responses={
        status.HTTP_401_UNAUTHORIZED: error_response("認証に失敗"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: unprocessable_response(
            "期間の指定の誤り"
        ),
    },
)

# 集計できる期間の日数（両端を含む）
MAX_RANGE_DAYS = 366


def get_today(current_user: CurrentUser, session: SessionDep) -> date:
    """ユーザーのタイムゾーンでの今日を返す。"""
    return today_in(session, current_user.timezone)


Today = Annotated[date, Depends(get_today)]


def get_period(
    today: Today,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
) -> tuple[date, date]:
    """集計する期間の、最初と最後の日を返す。"""
    first, last = resolve_period(date_from, date_to, today)
    if (last - first).days + 1 > MAX_RANGE_DAYS:
        raise ApiError(ErrorCode.PERIOD_TOO_LONG)
    return first, last


Period = Annotated[tuple[date, date], Depends(get_period)]


def build_day(day: date, totals: list[CategoryTotal]) -> DayStats:
    by_category = [
        CategoryMinutes(
            category_id=total.category_id,
            name=total.name,
            color=total.color,
            minutes=to_minutes(total.seconds),
        )
        for total in totals
        # 1分未満のカテゴリは内訳に出さない
        if to_minutes(total.seconds) > 0
    ]
    return DayStats(
        date=day,
        # 秒を足してから分にする
        total_minutes=to_minutes(sum(total.seconds for total in totals)),
        by_category=by_category,
    )


@router.get("/daily", response_model=DailyStats)
def read_daily(
    period: Period, current_user: CurrentUser, session: SessionDep
) -> DailyStats:
    """日ごと・カテゴリごとの合計を返す。記録のない日も含める。"""
    assert current_user.id is not None
    first, last = period
    by_day: defaultdict[date, list[CategoryTotal]] = defaultdict(list)
    for total in daily_totals(
        session, current_user.id, current_user.timezone, first, last
    ):
        by_day[total.day].append(total)

    days = (first + timedelta(days=n) for n in range((last - first).days + 1))
    return DailyStats(days=[build_day(day, by_day[day]) for day in days])


def to_ratio(seconds: Decimal, total: Decimal) -> float:
    """全体に対する割合を、小数第3位を四捨五入して返す。"""
    return float((seconds / total).quantize(Decimal("0.01"), ROUND_HALF_UP))


@router.get("/by-category", response_model=CategoryStats)
def read_by_category(
    period: Period, current_user: CurrentUser, session: SessionDep
) -> CategoryStats:
    """期間のカテゴリ別の合計と割合を、多い順に返す。"""
    assert current_user.id is not None
    totals = daily_totals(session, current_user.id, current_user.timezone, *period)
    total_seconds = sum((total.seconds for total in totals), Decimal(0))

    # 日ごとの合計を、カテゴリごとにまとめ直す
    grouped: defaultdict[int, list[CategoryTotal]] = defaultdict(list)
    for total in totals:
        grouped[total.category_id].append(total)
    sums = [
        (sum((total.seconds for total in days), Decimal(0)), days[0])
        for days in grouped.values()
    ]
    # 多い順。同じなら、カテゴリの登録順
    sums.sort(key=lambda item: (-item[0], item[1].category_id))

    categories = [
        CategoryShare(
            category_id=category.category_id,
            name=category.name,
            color=category.color,
            minutes=to_minutes(seconds),
            ratio=to_ratio(seconds, total_seconds),
        )
        for seconds, category in sums
        # 1分未満のカテゴリは内訳に出さない
        if to_minutes(seconds) > 0
    ]
    return CategoryStats(total_minutes=to_minutes(total_seconds), categories=categories)


@router.get("/summary", response_model=SummaryStats)
def read_summary(
    period: Period, today: Today, current_user: CurrentUser, session: SessionDep
) -> SummaryStats:
    """今日の合計、期間の合計と1日平均、連続学習日数を返す。"""
    assert current_user.id is not None
    first, last = period
    days = (last - first).days + 1
    in_range = daily_totals(
        session, current_user.id, current_user.timezone, first, last
    )
    range_seconds = sum((total.seconds for total in in_range), Decimal(0))
    # 今日の合計と連続学習日数は、期間の指定に関係なく、今日までの全記録から求める
    history = seconds_by_day(
        daily_totals(session, current_user.id, current_user.timezone, date.min, today)
    )
    # 合計が1分以上の日を、勉強した日と数える
    studied = {day for day, seconds in history.items() if to_minutes(seconds) > 0}
    return SummaryStats(
        range=StatsRange(date_from=first, date_to=last, days=days),
        today_minutes=to_minutes(history.get(today, Decimal(0))),
        range_total_minutes=to_minutes(range_seconds),
        daily_average_minutes=to_minutes(range_seconds / days),
        streak_days=count_streak_days(studied, today),
    )
