from collections.abc import Sequence
from datetime import date, datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query, status
from psycopg.errors import ExclusionViolation, UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, or_, select

from app.dependencies import CurrentUser, SessionDep
from app.models import Category, StudySession, User, utc_now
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
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "認証に失敗"}},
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
        raise HTTPException(status.HTTP_404_NOT_FOUND, "記録がありません")
    return record


def already_running() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "すでに計測中です")


MAX_DURATION = timedelta(hours=24)


def unprocessable(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail)


def overlapping() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "ほかの記録と時間が重なります")


def save_record(session: Session, record: StudySession) -> StudySession:
    """記録を保存する。同時のリクエストが API の確認をすり抜けても、DB の制約で防ぐ。"""
    session.add(record)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if isinstance(error.orig, UniqueViolation):
            raise already_running() from error
        if isinstance(error.orig, ExclusionViolation):
            raise overlapping() from error
        raise
    session.refresh(record)
    return record


def get_usable_category(
    category_id: int, current_user: User, session: Session
) -> Category:
    """記録に使えるカテゴリを返す。他人のものは 404、アーカイブ済みは 422。"""
    category = get_own_category(category_id, current_user, session)
    if category.is_archived:
        raise unprocessable("アーカイブ済みのカテゴリには記録できません")
    return category


def check_period(started_at: datetime, ended_at: datetime | None) -> None:
    """手動で指定した開始と終了を確認する。ended_at が None なら計測中。"""
    if ended_at is None:
        if started_at > utc_now():
            raise unprocessable("未来の時刻は登録できません")
        return
    if ended_at <= started_at:
        raise unprocessable("終了は開始より後にしてください")
    if ended_at - started_at > MAX_DURATION:
        raise unprocessable("1件の長さは24時間までです")
    if ended_at > utc_now():
        raise unprocessable("未来の時刻は登録できません")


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
        raise overlapping()


# from、to を省略したときの日数
DEFAULT_DAYS = 7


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
        raise unprocessable("from は to 以前の日付にしてください")
    return first, last


def start_of_day(day: date, timezone: ZoneInfo) -> datetime:
    """その地域で day が始まる時刻を返す。夏時間の分は ZoneInfo が反映する。"""
    return datetime.combine(day, time.min, tzinfo=timezone)


@router.get(
    "",
    response_model=list[StudySessionPublic],
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "カテゴリがない"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "入力の誤り"},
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
    timezone = ZoneInfo(current_user.timezone)
    today = utc_now().astimezone(timezone).date()
    first, last = resolve_period(date_from, date_to, today)

    statement = select(StudySession).where(
        StudySession.user_id == current_user.id,
        StudySession.started_at >= start_of_day(first, timezone),
    )
    # date.max には翌日がないので、上限を付けない
    if last < date.max:
        next_day = last + timedelta(days=1)
        statement = statement.where(
            StudySession.started_at < start_of_day(next_day, timezone)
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
        status.HTTP_404_NOT_FOUND: {"description": "カテゴリがない"},
        status.HTTP_409_CONFLICT: {"description": "計測中の記録がある"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "入力の誤り、またはアーカイブ済みのカテゴリ"
        },
    },
)
def start_timer(
    body: TimerStart, current_user: CurrentUser, session: SessionDep
) -> StudySession:
    assert current_user.id is not None
    get_usable_category(body.category_id, current_user, session)
    if find_running(session, current_user.id):
        raise already_running()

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
    responses={status.HTTP_409_CONFLICT: {"description": "計測中の記録がない"}},
)
def stop_timer(
    current_user: CurrentUser, session: SessionDep, body: TimerStop | None = None
) -> StudySession:
    assert current_user.id is not None
    # 同時に停止が来ても、後の方は待たされて「計測中なし」になる
    record = find_running(session, current_user.id, for_update=True)
    if record is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "計測中の記録がありません")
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
        status.HTTP_404_NOT_FOUND: {"description": "カテゴリがない"},
        status.HTTP_409_CONFLICT: {"description": "ほかの記録と時間が重なる"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "入力の誤り、またはアーカイブ済みのカテゴリ"
        },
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
        status.HTTP_404_NOT_FOUND: {"description": "記録またはカテゴリがない"},
        status.HTTP_409_CONFLICT: {"description": "ほかの記録と時間が重なる"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "入力の誤り、またはアーカイブ済みのカテゴリへの変更"
        },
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
        raise unprocessable("終了した記録は計測中に戻せません")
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
    responses={status.HTTP_404_NOT_FOUND: {"description": "記録がない"}},
)
def delete_record(
    record_id: int, current_user: CurrentUser, session: SessionDep
) -> None:
    """記録を削除する。計測中の記録も削除できる。"""
    assert current_user.id is not None
    session.delete(get_own_record(session, current_user.id, record_id))
    session.commit()
