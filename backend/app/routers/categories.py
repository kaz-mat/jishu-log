from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, status
from psycopg.errors import ForeignKeyViolation, UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.dependencies import CurrentUser, SessionDep
from app.errors import (
    ApiError,
    ErrorCode,
    error_response,
    invalid_input_response,
)
from app.models import Category
from app.schemas import CategoryCreate, CategoryPublic, CategoryUpdate

router = APIRouter(
    prefix="/categories",
    tags=["categories"],
    responses={status.HTTP_401_UNAUTHORIZED: error_response("認証に失敗")},
)

# id の列（integer）に入る最大の値
MAX_ID = 2**31 - 1


def get_own_category(
    category_id: int, current_user: CurrentUser, session: SessionDep
) -> Category:
    """自分のカテゴリを取り出す。存在しないものも他人のものも、同じ 404 にする。"""
    category = None
    # 範囲外の値を DB に渡すとエラー（500）になるので、先に除く
    if 0 < category_id <= MAX_ID:
        statement = select(Category).where(
            Category.id == category_id, Category.user_id == current_user.id
        )
        category = session.exec(statement).first()
    if category is None:
        raise ApiError(ErrorCode.CATEGORY_NOT_FOUND)
    return category


OwnCategory = Annotated[Category, Depends(get_own_category)]


def save(session: Session, category: Category) -> Category:
    """カテゴリを保存する。同じユーザーに同名があれば 409。"""
    session.add(category)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if isinstance(error.orig, UniqueViolation):
            raise ApiError(ErrorCode.CATEGORY_NAME_TAKEN) from error
        raise
    session.refresh(category)
    return category


@router.get(
    "",
    response_model=list[CategoryPublic],
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: invalid_input_response()},
)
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
    responses={
        status.HTTP_409_CONFLICT: error_response("同名のカテゴリがある"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: invalid_input_response(),
    },
)
def create_category(
    body: CategoryCreate, current_user: CurrentUser, session: SessionDep
) -> Category:
    # 認証で DB から読んだユーザーには、必ず id がある
    assert current_user.id is not None
    category = Category(user_id=current_user.id, **body.model_dump())
    return save(session, category)


@router.patch(
    "/{category_id}",
    response_model=CategoryPublic,
    responses={
        status.HTTP_404_NOT_FOUND: error_response("カテゴリがない"),
        status.HTTP_409_CONFLICT: error_response("同名のカテゴリがある"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: invalid_input_response(),
    },
)
def update_category(
    body: CategoryUpdate, category: OwnCategory, session: SessionDep
) -> Category:
    category.sqlmodel_update(body.model_dump(exclude_unset=True))
    return save(session, category)


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_404_NOT_FOUND: error_response("カテゴリがない"),
        status.HTTP_409_CONFLICT: error_response("学習記録がある"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: invalid_input_response(),
    },
)
def delete_category(category: OwnCategory, session: SessionDep) -> None:
    session.delete(category)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        # 記録があるかは、DB の外部キーで判定する（同時に記録が増えても防げる）
        if isinstance(error.orig, ForeignKeyViolation):
            raise ApiError(ErrorCode.CATEGORY_HAS_SESSIONS) from error
        raise
