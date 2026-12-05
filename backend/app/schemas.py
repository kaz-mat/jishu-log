"""API のリクエストとレスポンスの型。"""

from datetime import UTC, date, datetime
from functools import lru_cache
from typing import Annotated
from zoneinfo import available_timezones

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)

from app.models import DEFAULT_CATEGORY_COLOR

# 受け付けないタイムゾーン名
EXCLUDED_TIMEZONES = {
    # OS によって一覧に含まれるが、IANA の地域名ではない
    "localtime",
    # PostgreSQL では略称として扱われ、夏時間が反映されない
    "CET",
    "EET",
    "MET",
    "WET",
}


@lru_cache
def timezone_names() -> frozenset[str]:
    return frozenset(available_timezones() - EXCLUDED_TIMEZONES)


def validate_timezone(value: str) -> str:
    if value not in timezone_names():
        raise ValueError("Unknown time zone")
    return value


Email = Annotated[EmailStr, AfterValidator(str.lower)]
TimezoneName = Annotated[str, AfterValidator(validate_timezone)]
# DB の接続の設定にかかわらず、UTC（末尾が Z）で返す
UtcDatetime = Annotated[datetime, AfterValidator(lambda value: value.astimezone(UTC))]

CategoryName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]
CategoryDescription = Annotated[str, StringConstraints(max_length=1000)]
Note = Annotated[str, StringConstraints(max_length=1000)]
Color = Annotated[
    str, StringConstraints(pattern=r"^#[0-9A-Fa-f]{6}$"), AfterValidator(str.upper)
]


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


class CategoryCreate(BaseModel):
    name: CategoryName
    description: CategoryDescription | None = None
    color: Color = DEFAULT_CATEGORY_COLOR


class CategoryUpdate(BaseModel):
    """送られた項目だけを変更する。None は「送られていない」を表す既定値。"""

    name: CategoryName | None = None
    description: CategoryDescription | None = None
    color: Color | None = None
    is_archived: bool | None = None

    # 既定値には実行されないので、null が送られた場合だけ失敗する
    @field_validator("name", "color", "is_archived", mode="before")
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("null is not allowed")
        return value


class CategoryPublic(BaseModel):
    id: int
    name: str
    description: str | None
    color: str
    is_archived: bool
    created_at: UtcDatetime
    updated_at: UtcDatetime


class TimerStart(BaseModel):
    category_id: int
    note: Note | None = None


class TimerStop(BaseModel):
    note: Note | None = None


class StudySessionCreate(BaseModel):
    category_id: int
    # タイムゾーンのない時刻は受け付けない
    started_at: AwareDatetime
    ended_at: AwareDatetime
    note: Note | None = None


class StudySessionUpdate(BaseModel):
    """送られた項目だけを変更する。None は「送られていない」を表す既定値。"""

    category_id: int | None = None
    started_at: AwareDatetime | None = None
    ended_at: AwareDatetime | None = None
    note: Note | None = None

    # ended_at の null は、記録が計測中かどうかで扱いが変わるので、API で確認する
    @field_validator("category_id", "started_at", mode="before")
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("null is not allowed")
        return value


class StudySessionPublic(BaseModel):
    id: int
    category_id: int
    started_at: UtcDatetime
    ended_at: UtcDatetime | None
    note: str | None
    created_at: UtcDatetime
    updated_at: UtcDatetime


class CategoryMinutes(BaseModel):
    category_id: int
    name: str
    color: str
    minutes: int


# 項目名の date が型の date と重なるので、型に別の名前を付ける
CalendarDate = date


class DayStats(BaseModel):
    date: CalendarDate
    total_minutes: int
    by_category: list[CategoryMinutes]


class DailyStats(BaseModel):
    days: list[DayStats]


class CategoryShare(CategoryMinutes):
    ratio: float


class CategoryStats(BaseModel):
    total_minutes: int
    categories: list[CategoryShare]


class StatsRange(BaseModel):
    # from は Python の予約語なので、応答の項目名だけを from にする
    date_from: date = Field(serialization_alias="from")
    date_to: date = Field(serialization_alias="to")
    days: int


class SummaryStats(BaseModel):
    range: StatsRange
    today_minutes: int
    range_total_minutes: int
    daily_average_minutes: int
    streak_days: int
