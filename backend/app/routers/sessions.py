from collections.abc import Sequence
from datetime import date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Query, status
from psycopg.errors import ExclusionViolation, UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, or_, select

from app.dependencies import CurrentUser, SessionDep
from app.errors import (
    ApiError,
    ErrorCode,
    error_response,
    invalid_input_response,
    unprocessable_response,
)
from app.models import Category, StudySession, User, utc_now
from app.periods import local_start_date, resolve_period, today_in
from app.routers.categories import MAX_ID, get_own_category
from app.schemas import (
    StudySessionCreate,
    StudySessionPublic,
    StudySessionUpdate,
    TimerStart,
    TimerStop,
)

router = APIRouter(
    prefix="/sessions",
    tags=["sessions"],
    responses={status.HTTP_401_UNAUTHORIZED: error_response("認証に失敗")},
)


def find_running(
    session: Session, user_id: int, *, for_update: bool = False
) -> StudySession | None:
    """計測中の記録を返す。for_update なら、トランザクションの終了まで行をロックする。"""
    statement = select(StudySession).where(
        StudySession.user_id == user_id, col(StudySession.ended_at).is_(None)
    )
    if for_update:
        statement = statement.with_for_update()
    return session.exec(statement).first()


def get_own_record(
    session: Session, user_id: int, record_id: int, *, for_update: bool = False
) -> StudySession:
    """自分の記録を取り出す。存在しないものも他人のものも、同じ 404 にする。"""
    record = None
    if 0 < record_id <= MAX_ID:
        statement = select(StudySession).where(
            StudySession.id == record_id, StudySession.user_id == user_id
        )
        if for_update:
            statement = statement.with_for_update()
        record = session.exec(statement).first()
    if record is None:
        raise ApiError(ErrorCode.SESSION_NOT_FOUND)
    return record


MAX_DURATION = timedelta(hours=24)


def save_record(session: Session, record: StudySession) -> StudySession:
    """記録を保存する。同時のリクエストが API の確認をすり抜けても、DB の制約で防ぐ。"""
    session.add(record)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if isinstance(error.orig, UniqueViolation):
            raise ApiError(ErrorCode.TIMER_ALREADY_RUNNING) from error
        if isinstance(error.orig, ExclusionViolation):
            raise ApiError(ErrorCode.SESSION_OVERLAP) from error
        raise
    session.refresh(record)
    return record


def get_usable_category(
    category_id: int, current_user: User, session: Session
) -> Category:
    """記録に使えるカテゴリを返す。他人のものは 404、アーカイブ済みは 422。"""
    category = get_own_category(category_id, current_user, session)
    if category.is_archived:
        raise ApiError(ErrorCode.CATEGORY_ARCHIVED)
    return category


def check_period(started_at: datetime, ended_at: datetime | None) -> None:
    """手動で指定した開始と終了を確認する。ended_at が None なら計測中。"""
    if ended_at is None:
        if started_at > utc_now():
            raise ApiError(ErrorCode.TIME_IN_FUTURE)
        return
    if ended_at <= started_at:
        raise ApiError(ErrorCode.END_NOT_AFTER_START)
    if ended_at - started_at > MAX_DURATION:
        raise ApiError(ErrorCode.SESSION_TOO_LONG)
    if ended_at > utc_now():
        raise ApiError(ErrorCode.TIME_IN_FUTURE)


def check_overlap(
    session: Session,
    user_id: int,
    started_at: datetime,
    ended_at: datetime | None,
    *,
    exclude_id: int | None = None,
) -> None:
    """同じユーザーの記録と時間が重なれば 409。exclude_id は修正中の記録。"""
    # 計測中の記録は、開始以降ずっと続くとみなす。
    # 終了と開始が同じ時刻なら重ならないので、等号は含めない
    statement = select(StudySession).where(
        StudySession.user_id == user_id,
        or_(
            col(StudySession.ended_at).is_(None),
            col(StudySession.ended_at) > started_at,
        ),
    )
    if ended_at is not None:
        statement = statement.where(StudySession.started_at < ended_at)
    if exclude_id is not None:
        statement = statement.where(StudySession.id != exclude_id)
    if session.exec(statement).first():
        raise ApiError(ErrorCode.SESSION_OVERLAP)


@router.get(
    "",
    response_model=list[StudySessionPublic],
    responses={
        status.HTTP_404_NOT_FOUND: error_response("カテゴリがない"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: unprocessable_response(
            "入力の誤り、または期間の指定の誤り"
        ),
    },
)
def list_records(
    current_user: CurrentUser,
    session: SessionDep,
    # from は Python の予約語なので、引数名を変えて alias で指定する
    date_from: Annotated[date | None, Query(alias="from")] = None,
    date_to: Annotated[date | None, Query(alias="to")] = None,
    category_id: int | None = None,
) -> Sequence[StudySession]:
    """開始した日が期間に入る記録を、新しい順に返す。"""
    today = today_in(session, current_user.timezone)
    first, last = resolve_period(date_from, date_to, today)

    statement = select(StudySession).where(
        StudySession.user_id == current_user.id,
        local_start_date(current_user.timezone).between(first, last),
    )
    if category_id is not None:
        get_own_category(category_id, current_user, session)
        statement = statement.where(StudySession.category_id == category_id)
    return session.exec(statement.order_by(col(StudySession.started_at).desc())).all()


@router.post(
    "/start",
    status_code=status.HTTP_201_CREATED,
    response_model=StudySessionPublic,
    responses={
        status.HTTP_404_NOT_FOUND: error_response("カテゴリがない"),
        status.HTTP_409_CONFLICT: error_response("計測中の記録がある"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: unprocessable_response(
            "入力の誤り、またはアーカイブ済みのカテゴリ"
        ),
    },
)
def start_timer(
    body: TimerStart, current_user: CurrentUser, session: SessionDep
) -> StudySession:
    assert current_user.id is not None
    get_usable_category(body.category_id, current_user, session)
    if find_running(session, current_user.id):
        raise ApiError(ErrorCode.TIMER_ALREADY_RUNNING)

    record = StudySession(
        user_id=current_user.id,
        category_id=body.category_id,
        started_at=utc_now(),
        note=body.note,
    )
    return save_record(session, record)


@router.get("/current", response_model=StudySessionPublic | None)
def read_current(current_user: CurrentUser, session: SessionDep) -> StudySession | None:
    """計測中の記録を返す。なければ null。"""
    assert current_user.id is not None
    return find_running(session, current_user.id)


@router.post(
    "/stop",
    response_model=StudySessionPublic,
    responses={
        status.HTTP_409_CONFLICT: error_response("計測中の記録がない"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: invalid_input_response(),
    },
)
def stop_timer(
    current_user: CurrentUser, session: SessionDep, body: TimerStop | None = None
) -> StudySession:
    assert current_user.id is not None
    # 同時に停止が来ても、後の方は待たされて「計測中なし」になる
    record = find_running(session, current_user.id, for_update=True)
    if record is None:
        raise ApiError(ErrorCode.TIMER_NOT_RUNNING)
    record.ended_at = utc_now()
    # note を送っていない場合は、元のメモを残す
    if body and "note" in body.model_fields_set:
        record.note = body.note
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=StudySessionPublic,
    responses={
        status.HTTP_404_NOT_FOUND: error_response("カテゴリがない"),
        status.HTTP_409_CONFLICT: error_response("ほかの記録と時間が重なる"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: unprocessable_response(
            "入力の誤り、またはアーカイブ済みのカテゴリ"
        ),
    },
)
def create_record(
    body: StudySessionCreate, current_user: CurrentUser, session: SessionDep
) -> StudySession:
    """記録を手動で登録する。"""
    assert current_user.id is not None
    get_usable_category(body.category_id, current_user, session)
    check_period(body.started_at, body.ended_at)
    check_overlap(session, current_user.id, body.started_at, body.ended_at)

    record = StudySession(user_id=current_user.id, **body.model_dump())
    return save_record(session, record)


@router.patch(
    "/{record_id}",
    response_model=StudySessionPublic,
    responses={
        status.HTTP_404_NOT_FOUND: error_response("記録またはカテゴリがない"),
        status.HTTP_409_CONFLICT: error_response("ほかの記録と時間が重なる"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: unprocessable_response(
            "入力の誤り、またはアーカイブ済みのカテゴリへの変更"
        ),
    },
)
def update_record(
    record_id: int,
    body: StudySessionUpdate,
    current_user: CurrentUser,
    session: SessionDep,
) -> StudySession:
    """送られた項目だけを修正する。"""
    assert current_user.id is not None
    # 同時に停止が来ても、停止した時刻を上書きしないように行をロックする
    record = get_own_record(session, current_user.id, record_id, for_update=True)
    changes = body.model_dump(exclude_unset=True)

    if "ended_at" in changes and body.ended_at is None and record.ended_at:
        raise ApiError(ErrorCode.CANNOT_RESUME_SESSION)
    # 元のカテゴリのままなら、アーカイブ済みでも修正できる
    if body.category_id is not None and body.category_id != record.category_id:
        get_usable_category(body.category_id, current_user, session)
    # メモやカテゴリだけの修正では、時刻を確認しない
    if "started_at" in changes or "ended_at" in changes:
        started_at = body.started_at or record.started_at
        ended_at = changes.get("ended_at", record.ended_at)
        check_period(started_at, ended_at)
        check_overlap(
            session, current_user.id, started_at, ended_at, exclude_id=record.id
        )

    record.sqlmodel_update(changes)
    return save_record(session, record)


@router.delete(
    "/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_404_NOT_FOUND: error_response("記録がない"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: invalid_input_response(),
    },
)
def delete_record(
    record_id: int, current_user: CurrentUser, session: SessionDep
) -> None:
    """記録を削除する。計測中の記録も削除できる。"""
    assert current_user.id is not None
    session.delete(get_own_record(session, current_user.id, record_id))
    session.commit()
