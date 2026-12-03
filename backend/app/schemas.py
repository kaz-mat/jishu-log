"""API のリクエストとレスポンスの型。"""

from datetime import UTC, datetime
from functools import lru_cache
from typing import Annotated
from zoneinfo import available_timezones

from pydantic import AfterValidator, BaseModel, EmailStr, Field


@lru_cache
def timezone_names() -> frozenset[str]:
    # localtime は OS によって一覧に含まれるが、IANA の地域名ではない
    return frozenset(available_timezones() - {"localtime"})


def validate_timezone(value: str) -> str:
    if value not in timezone_names():
        raise ValueError("存在しないタイムゾーンです")
    return value


Email = Annotated[EmailStr, AfterValidator(str.lower)]
TimezoneName = Annotated[str, AfterValidator(validate_timezone)]
# DB の接続の設定にかかわらず、UTC（末尾が Z）で返す
UtcDatetime = Annotated[datetime, AfterValidator(lambda value: value.astimezone(UTC))]


class UserCreate(BaseModel):
    email: Email
    password: str = Field(min_length=8, max_length=128)
    timezone: TimezoneName


class UserUpdate(BaseModel):
    timezone: TimezoneName


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserPublic(BaseModel):
    id: int
    email: str
    timezone: str
    created_at: UtcDatetime
