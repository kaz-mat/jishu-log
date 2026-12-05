from datetime import date, timedelta

import pytest

from app.stats import count_streak_days

TODAY = date(2026, 12, 2)


@pytest.mark.parametrize(
    ("days_ago", "expected"),
    [
        ([], 0),
        ([0], 1),
        ([1], 1),  # 今日はまだでも、昨日まで続いていれば途切れない
        ([2, 3], 0),  # 昨日も今日もなければ途切れる
        ([0, 1, 2, 3], 4),
        ([1, 2, 3], 3),
        ([0, 1, 3, 4], 2),  # 空いた日より前は数えない
    ],
)
def test_counts_consecutive_days(days_ago: list[int], expected: int) -> None:
    studied = {TODAY - timedelta(days=n) for n in days_ago}

    assert count_streak_days(studied, TODAY) == expected


def test_counts_across_month_and_year() -> None:
    studied = {date(2026, 12, 31), date(2027, 1, 1)}

    assert count_streak_days(studied, date(2027, 1, 1)) == 2
