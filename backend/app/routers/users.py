from fastapi import APIRouter, status

from app.dependencies import CurrentUser
from app.models import User
from app.schemas import UserPublic

router = APIRouter(
    prefix="/users",
    tags=["users"],
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "認証に失敗"}},
)


@router.get("/me", response_model=UserPublic)
def read_me(current_user: CurrentUser) -> User:
    return current_user
