from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, status
from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, or_, select

from app.dependencies import CurrentUser, SessionDep
from app.models import Category, StudySession, User, utc_now
from app.routers.categories import get_own_category
from app.schemas import (
    StudySessionCreate,
    StudySessionPublic,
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


def already_running() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "すでに計測中です")


MAX_DURATION = timedelta(hours=24)


def unprocessable(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail)


def get_usable_category(
    category_id: int, current_user: User, session: Session
) -> Category:
    """記録に使えるカテゴリを返す。他人のものは 404、アーカイブ済みは 422。"""
    category = get_own_category(category_id, current_user, session)
    if category.is_archived:
        raise unprocessable("アーカイブ済みのカテゴリには記録できません")
    return category


def check_period(started_at: datetime, ended_at: datetime) -> None:
    """手動で指定した開始と終了を確認する。"""
    if ended_at <= started_at:
        raise unprocessable("終了は開始より後にしてください")
    if ended_at - started_at > MAX_DURATION:
        raise unprocessable("1件の長さは24時間までです")
    if ended_at > utc_now():
        raise unprocessable("未来の時刻は登録できません")


def check_overlap(
    session: Session, user_id: int, started_at: datetime, ended_at: datetime
) -> None:
    """同じユーザーの記録と時間が重なれば 409。"""
    # 終了と開始が同じ時刻なら重ならないので、等号は含めない
    statement = select(StudySession).where(
        StudySession.user_id == user_id,
        StudySession.started_at < ended_at,
        or_(
            # 計測中の記録は、開始以降ずっと続くとみなす
            col(StudySession.ended_at).is_(None),
            col(StudySession.ended_at) > started_at,
        ),
    )
    if session.exec(statement).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "ほかの記録と時間が重なります")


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
    session.add(record)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        # 同時のリクエストが上の確認をすり抜けても、DB の一意インデックスで防ぐ
        if isinstance(error.orig, UniqueViolation):
            raise already_running() from error
        raise
    session.refresh(record)
    return record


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
    session.add(record)
    session.commit()
    session.refresh(record)
    return record
