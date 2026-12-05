"""from、to で指定する期間の扱い。記録の一覧と集計で使う。"""

from datetime import date

from fastapi import HTTPException, status
from sqlalchemy import Cast, Date, cast, func
from sqlmodel import col

from app.models import StudySession

# from、to を省略したときの日数
DEFAULT_DAYS = 7


def local_start_date(timezone_name: str) -> Cast[date]:
    """記録を開始した、その地域での日付を表す SQL の式。

    一覧と集計で同じ式を使い、日付の判定を PostgreSQL にそろえる。
    """
    # timezone(zone, t) は t AT TIME ZONE zone と同じで、その地域の日時になる
    local_start = func.timezone(timezone_name, col(StudySession.started_at))
    return cast(local_start, Date)


def resolve_period(
    date_from: date | None, date_to: date | None, today: date
) -> tuple[date, date]:
    """省略された日付を補って、期間の最初と最後の日を返す。"""
    last = date_to or today
    if date_from is None:
        # 最後の日を含めて7日間。date.min より前の日付は作れないので、そこで止める
        first = date.fromordinal(max(last.toordinal() - (DEFAULT_DAYS - 1), 1))
    else:
        first = date_from
    if first > last:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "from は to 以前の日付にしてください"
        )
    return first, last
