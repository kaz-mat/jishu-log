"""API が返すエラー。画面は detail の文章ではなく、code で判別する。"""

from enum import StrEnum
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ErrorCode(StrEnum):
    """docs/spec.md「エラーの応答」のコード。一度公開した値は変えない。"""

    NOT_AUTHENTICATED = "not_authenticated"
    INVALID_CREDENTIALS = "invalid_credentials"
    CATEGORY_NOT_FOUND = "category_not_found"
    SESSION_NOT_FOUND = "session_not_found"
    EMAIL_ALREADY_REGISTERED = "email_already_registered"
    CATEGORY_NAME_TAKEN = "category_name_taken"
    CATEGORY_HAS_SESSIONS = "category_has_sessions"
    TIMER_ALREADY_RUNNING = "timer_already_running"
    TIMER_NOT_RUNNING = "timer_not_running"
    SESSION_OVERLAP = "session_overlap"
    CATEGORY_ARCHIVED = "category_archived"
    END_NOT_AFTER_START = "end_not_after_start"
    SESSION_TOO_LONG = "session_too_long"
    TIME_IN_FUTURE = "time_in_future"
    CANNOT_RESUME_SESSION = "cannot_resume_session"
    INVALID_PERIOD = "invalid_period"
    PERIOD_TOO_LONG = "period_too_long"
    # 入力の型の誤り。detail が配列になるので、ERRORS には入れない
    VALIDATION_ERROR = "validation_error"


# コードごとのステータスと説明
ERRORS: dict[ErrorCode, tuple[int, str]] = {
    ErrorCode.NOT_AUTHENTICATED: (
        status.HTTP_401_UNAUTHORIZED,
        "Not authenticated",
    ),
    ErrorCode.INVALID_CREDENTIALS: (
        status.HTTP_401_UNAUTHORIZED,
        "Incorrect email or password",
    ),
    ErrorCode.CATEGORY_NOT_FOUND: (status.HTTP_404_NOT_FOUND, "Category not found"),
    ErrorCode.SESSION_NOT_FOUND: (status.HTTP_404_NOT_FOUND, "Session not found"),
    ErrorCode.EMAIL_ALREADY_REGISTERED: (
        status.HTTP_409_CONFLICT,
        "This email address is already registered",
    ),
    ErrorCode.CATEGORY_NAME_TAKEN: (
        status.HTTP_409_CONFLICT,
        "A category with this name already exists",
    ),
    ErrorCode.CATEGORY_HAS_SESSIONS: (
        status.HTTP_409_CONFLICT,
        "A category with sessions cannot be deleted. Archive it instead",
    ),
    ErrorCode.TIMER_ALREADY_RUNNING: (
        status.HTTP_409_CONFLICT,
        "A timer is already running",
    ),
    ErrorCode.TIMER_NOT_RUNNING: (status.HTTP_409_CONFLICT, "No timer is running"),
    ErrorCode.SESSION_OVERLAP: (
        status.HTTP_409_CONFLICT,
        "The time overlaps with another session",
    ),
    ErrorCode.CATEGORY_ARCHIVED: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "Sessions cannot be recorded in an archived category",
    ),
    ErrorCode.END_NOT_AFTER_START: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "The end time must be after the start time",
    ),
    ErrorCode.SESSION_TOO_LONG: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "A session cannot be longer than 24 hours",
    ),
    ErrorCode.TIME_IN_FUTURE: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "Future times cannot be recorded",
    ),
    ErrorCode.CANNOT_RESUME_SESSION: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "A finished session cannot be set back to running",
    ),
    ErrorCode.INVALID_PERIOD: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "'from' must be on or before 'to'",
    ),
    ErrorCode.PERIOD_TOO_LONG: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "The period must be 366 days or less",
    ),
}


class ApiError(HTTPException):
    """コードを持つエラー。ステータスと説明は ERRORS から決まる。"""

    def __init__(self, code: ErrorCode) -> None:
        status_code, detail = ERRORS[code]
        # 401 には、認証の方式を伝えるヘッダーを付ける
        headers = None
        if status_code == status.HTTP_401_UNAUTHORIZED:
            headers = {"WWW-Authenticate": "Bearer"}
        super().__init__(status_code, detail, headers)
        self.code = code


class ErrorResponse(BaseModel):
    code: ErrorCode
    detail: str


class ValidationErrorItem(BaseModel):
    loc: list[str | int]
    type: str
    msg: str


class ValidationErrorResponse(BaseModel):
    code: Literal[ErrorCode.VALIDATION_ERROR]
    detail: list[ValidationErrorItem]


# 以下は、ルーターの responses に指定して、/openapi.json にエラーの形を載せる
def error_response(description: str) -> dict[str, Any]:
    return {"model": ErrorResponse, "description": description}


def invalid_input_response() -> dict[str, Any]:
    """入力の型の誤りだけが起こる 422。"""
    return {"model": ValidationErrorResponse, "description": "入力の誤り"}


def unprocessable_response(description: str) -> dict[str, Any]:
    """入力の型の誤りと、コード付きの誤りの両方が起こる 422。"""
    model = ErrorResponse | ValidationErrorResponse
    return {"model": model, "description": description}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    def handle_api_error(request: Request, error: ApiError) -> JSONResponse:
        return JSONResponse(
            {"code": error.code, "detail": error.detail},
            status_code=error.status_code,
            headers=error.headers,
        )

    @app.exception_handler(RequestValidationError)
    def handle_validation_error(
        request: Request, error: RequestValidationError
    ) -> JSONResponse:
        # detail は FastAPI の標準の形のままにして、code を付ける
        return JSONResponse(
            {
                "code": ErrorCode.VALIDATION_ERROR,
                "detail": jsonable_encoder(error.errors()),
            },
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
