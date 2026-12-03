from fastapi import APIRouter, HTTPException, status
from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError

from app.dependencies import SessionDep
from app.models import User
from app.schemas import UserCreate, UserPublic
from app.security import hash_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserPublic,
    responses={status.HTTP_409_CONFLICT: {"description": "メールアドレスが登録済み"}},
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
            raise HTTPException(
                status.HTTP_409_CONFLICT, "このメールアドレスは登録済みです"
            ) from error
        raise
    session.refresh(user)
    return user
