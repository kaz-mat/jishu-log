from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from app.dependencies import SessionDep
from app.errors import (
    ApiError,
    ErrorCode,
    error_response,
    invalid_input_response,
)
from app.models import User
from app.schemas import Token, UserCreate, UserPublic
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

# 未登録のメールアドレスでも照合して、応答時間で登録の有無が分からないようにする
DUMMY_PASSWORD_HASH = hash_password("dummy-password")


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserPublic,
    responses={
        status.HTTP_409_CONFLICT: error_response("メールアドレスが登録済み"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: invalid_input_response(),
    },
)
def register(body: UserCreate, session: SessionDep) -> User:
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        timezone=body.timezone,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        # 事前に検索せず DB の一意制約で判定するので、同時の登録でも 409 になる
        if isinstance(error.orig, UniqueViolation):
            raise ApiError(ErrorCode.EMAIL_ALREADY_REGISTERED) from error
        raise
    session.refresh(user)
    return user


@router.post(
    "/login",
    responses={
        status.HTTP_401_UNAUTHORIZED: error_response("認証に失敗"),
        status.HTTP_422_UNPROCESSABLE_CONTENT: invalid_input_response(),
    },
)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep
) -> Token:
    """ログインして JWT を受け取る。`username` にはメールアドレスを指定する。"""
    # OAuth2 の規格で項目名は username だが、この API ではメールアドレスを受け取る
    email = form.username.lower()
    user = session.exec(select(User).where(User.email == email)).first()
    password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    password_matches = verify_password(form.password, password_hash)
    if user is None or user.id is None or not password_matches:
        raise ApiError(ErrorCode.INVALID_CREDENTIALS)
    return Token(access_token=create_access_token(user.id))
