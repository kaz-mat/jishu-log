from fastapi import APIRouter, HTTPException, status
from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.dependencies import CurrentUser, SessionDep
from app.models import StudySession, utc_now
from app.routers.categories import get_own_category
from app.schemas import StudySessionPublic, TimerStart

router = APIRouter(
    prefix="/sessions",
    tags=["sessions"],
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "認証に失敗"}},
)


def find_running(session: Session, user_id: int) -> StudySession | None:
    """計測中の記録を返す。"""
    statement = select(StudySession).where(
        StudySession.user_id == user_id, col(StudySession.ended_at).is_(None)
    )
    return session.exec(statement).first()


def already_running() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "すでに計測中です")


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
    category = get_own_category(body.category_id, current_user, session)
    if category.is_archived:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "アーカイブ済みのカテゴリでは計測できません",
        )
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
