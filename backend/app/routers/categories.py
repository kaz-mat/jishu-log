from collections.abc import Sequence

from fastapi import APIRouter, HTTPException, status
from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.dependencies import CurrentUser, SessionDep
from app.models import Category
from app.schemas import CategoryCreate, CategoryPublic

router = APIRouter(
    prefix="/categories",
    tags=["categories"],
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "認証に失敗"}},
)


def save(session: Session, category: Category) -> Category:
    """カテゴリを保存する。同じユーザーに同名があれば 409。"""
    session.add(category)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if isinstance(error.orig, UniqueViolation):
            raise HTTPException(
                status.HTTP_409_CONFLICT, "同じ名前のカテゴリがあります"
            ) from error
        raise
    session.refresh(category)
    return category


@router.get("", response_model=list[CategoryPublic])
def list_categories(
    current_user: CurrentUser, session: SessionDep, include_archived: bool = False
) -> Sequence[Category]:
    statement = select(Category).where(Category.user_id == current_user.id)
    if not include_archived:
        statement = statement.where(col(Category.is_archived).is_(False))
    # id は登録のたびに増えるので、登録した順になる
    return session.exec(statement.order_by(col(Category.id))).all()


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=CategoryPublic,
    responses={status.HTTP_409_CONFLICT: {"description": "同名のカテゴリがある"}},
)
def create_category(
    body: CategoryCreate, current_user: CurrentUser, session: SessionDep
) -> Category:
    # 認証で DB から読んだユーザーには、必ず id がある
    assert current_user.id is not None
    category = Category(user_id=current_user.id, **body.model_dump())
    return save(session, category)
