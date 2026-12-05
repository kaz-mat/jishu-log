from fastapi import APIRouter, status

from app.dependencies import CurrentUser, SessionDep
from app.errors import (
    error_response,
    invalid_input_response,
)
from app.models import User
from app.schemas import UserPublic, UserUpdate

router = APIRouter(
    prefix="/users",
    tags=["users"],
    responses={status.HTTP_401_UNAUTHORIZED: error_response("認証に失敗")},
)


@router.get("/me", response_model=UserPublic)
def read_me(current_user: CurrentUser) -> User:
    return current_user


@router.patch(
    "/me",
    response_model=UserPublic,
    responses={status.HTTP_422_UNPROCESSABLE_CONTENT: invalid_input_response()},
)
def update_me(body: UserUpdate, current_user: CurrentUser, session: SessionDep) -> User:
    current_user.timezone = body.timezone
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    return current_user
