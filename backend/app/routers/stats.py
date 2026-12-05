from collections import defaultdict
from datetime import date, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies import CurrentUser, SessionDep
from app.models import utc_now
from app.periods import resolve_period
from app.schemas import CategoryMinutes, DailyStats, DayStats
from app.stats import CategoryTotal, daily_totals, to_minutes

router = APIRouter(
    prefix="/stats",
    tags=["stats"],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "認証に失敗"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "期間の指定の誤り"},
    },
)

# 集計できる期間の日数（両端を含む）
MAX_RANGE_DAYS = 366


def get_period(
    current_user: CurrentUser,
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
) -> tuple[date, date]:
    """集計する期間の、最初と最後の日を返す。"""
    today = utc_now().astimezone(ZoneInfo(current_user.timezone)).date()
    first, last = resolve_period(date_from, date_to, today)
    if (last - first).days + 1 > MAX_RANGE_DAYS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"期間は{MAX_RANGE_DAYS}日までです",
        )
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
