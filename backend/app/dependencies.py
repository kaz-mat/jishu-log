from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from app.db import get_session
from app.errors import ApiError, ErrorCode
from app.models import User
from app.security import decode_access_token

SessionDep = Annotated[Session, Depends(get_session)]

# Authorization ヘッダーからトークンを取り出す。tokenUrl は /docs の Authorize が使う。
# ヘッダーがない場合もコード付きの 401 にするので、自動のエラーは使わない
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)


def get_current_user(
    token: Annotated[str | None, Depends(oauth2_scheme)], session: SessionDep
) -> User:
    user_id = None if token is None else decode_access_token(token)
    user = None if user_id is None else session.get(User, user_id)
    if user is None:
        raise ApiError(ErrorCode.NOT_AUTHENTICATED)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
