from datetime import UTC, datetime, timedelta

import pytest
from psycopg.errors import (
    CheckViolation,
    ExclusionViolation,
    ForeignKeyViolation,
    UniqueViolation,
)
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app.models import Category, StudySession, User

STARTED_AT = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
ONE_HOUR = timedelta(hours=1)


def make_category(session: Session, email: str) -> Category:
    user = User(email=email, password_hash="hashed", timezone="Asia/Tokyo")
    session.add(user)
    session.commit()
    assert user.id is not None
    category = Category(user_id=user.id, name="Statistics")
    session.add(category)
    session.commit()
    session.refresh(category)
    return category


@pytest.fixture
def category(session: Session) -> Category:
    return make_category(session, "user@example.com")


def add_record(
    session: Session,
    category: Category,
    ended_at: datetime | None = None,
    *,
    started_at: datetime = STARTED_AT,
) -> StudySession:
    assert category.id is not None
    record = StudySession(
        user_id=category.user_id,
        category_id=category.id,
        started_at=started_at,
        ended_at=ended_at,
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def violation(error: pytest.ExceptionInfo[IntegrityError]) -> tuple[type, str | None]:
    """どの制約で拒否されたかを返す。"""
    original = error.value.orig
    assert isinstance(
        original,
        (CheckViolation, ExclusionViolation, ForeignKeyViolation, UniqueViolation),
    )
    return type(original), original.diag.constraint_name


def test_saves_running_record(session: Session, category: Category) -> None:
    record = add_record(session, category)

    assert record.id is not None
    assert record.ended_at is None
    assert record.note is None
    assert record.started_at == STARTED_AT
    assert record.created_at.utcoffset() is not None


def test_rejects_second_running_record(session: Session, category: Category) -> None:
    add_record(session, category)

    with pytest.raises(IntegrityError) as error:
        add_record(session, category)

    assert violation(error) == (
        UniqueViolation,
        "ix_study_sessions_one_running_per_user",
    )


def test_allows_adjacent_records(session: Session, category: Category) -> None:
    second = STARTED_AT + ONE_HOUR
    third = second + ONE_HOUR
    add_record(session, category, ended_at=second)
    add_record(session, category, ended_at=third, started_at=second)

    # 終了と開始が同じ時刻なら、計測中の記録も続けて持てる
    assert add_record(session, category, started_at=third).id is not None


@pytest.mark.parametrize(
    ("first_end", "start", "end"),
    [
        (ONE_HOUR, timedelta(0), ONE_HOUR),  # 同じ時間
        (ONE_HOUR, -ONE_HOUR, 2 * ONE_HOUR),  # 全体を含む
        (ONE_HOUR, ONE_HOUR / 2, None),  # 計測中の開始が、終了した記録の中
        (None, 5 * ONE_HOUR, 6 * ONE_HOUR),  # 計測中の記録より後
    ],
)
def test_rejects_overlapping_records(
    session: Session,
    category: Category,
    first_end: timedelta | None,
    start: timedelta,
    end: timedelta | None,
) -> None:
    add_record(
        session,
        category,
        ended_at=None if first_end is None else STARTED_AT + first_end,
    )

    with pytest.raises(IntegrityError) as error:
        add_record(
            session,
            category,
            ended_at=None if end is None else STARTED_AT + end,
            started_at=STARTED_AT + start,
        )

    assert violation(error) == (ExclusionViolation, "ex_study_sessions_no_overlap")


def test_allows_same_time_for_each_user(session: Session, category: Category) -> None:
    other = make_category(session, "other@example.com")
    add_record(session, category, ended_at=STARTED_AT + ONE_HOUR)

    assert add_record(session, other, ended_at=STARTED_AT + ONE_HOUR).id is not None


def test_allows_running_record_for_each_user(
    session: Session, category: Category
) -> None:
    other = make_category(session, "other@example.com")
    add_record(session, category)

    assert add_record(session, other).id is not None


@pytest.mark.parametrize("duration", [timedelta(0), -ONE_HOUR])
def test_rejects_end_not_after_start(
    session: Session, category: Category, duration: timedelta
) -> None:
    with pytest.raises(IntegrityError) as error:
        add_record(session, category, ended_at=STARTED_AT + duration)

    assert violation(error) == (
        CheckViolation,
        "ck_study_sessions_ended_after_started",
    )


def test_rejects_deleting_category_with_record(
    session: Session, category: Category
) -> None:
    add_record(session, category)
    session.delete(category)

    with pytest.raises(IntegrityError) as error:
        session.commit()

    assert violation(error)[0] is ForeignKeyViolation
