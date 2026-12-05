"""画面は /openapi.json から型を作るので、エラーの形が正しく載っていることを確認する。"""

import json
from collections.abc import Iterator
from typing import Any

import pytest

from app.errors import ErrorCode
from app.main import app

SCHEMA = app.openapi()


def operations() -> Iterator[tuple[str, dict[str, Any]]]:
    for path, methods in SCHEMA["paths"].items():
        for method, operation in methods.items():
            yield f"{method.upper()} {path}", operation


def referenced(response: dict[str, Any]) -> set[str]:
    """応答の本文が参照している型の名前。"""
    schema = response["content"]["application/json"]["schema"]
    refs = [item["$ref"] for item in schema.get("anyOf", [schema])]
    return {ref.rsplit("/", 1)[1] for ref in refs}


OPERATIONS = dict(operations())


@pytest.mark.parametrize("name", OPERATIONS)
def test_error_responses_include_code(name: str) -> None:
    for status, response in OPERATIONS[name]["responses"].items():
        if status.startswith("4"):
            assert referenced(response) <= {"ErrorResponse", "ValidationErrorResponse"}


@pytest.mark.parametrize("name", OPERATIONS)
def test_lists_422_only_for_operations_with_input(name: str) -> None:
    operation = OPERATIONS[name]
    has_input = "parameters" in operation or "requestBody" in operation

    assert ("422" in operation["responses"]) == has_input
    if has_input:
        assert "ValidationErrorResponse" in referenced(operation["responses"]["422"])


@pytest.mark.parametrize("name", OPERATIONS)
def test_lists_401_for_operations_with_login(name: str) -> None:
    operation = OPERATIONS[name]

    if "security" in operation:
        assert referenced(operation["responses"]["401"]) == {"ErrorResponse"}


@pytest.mark.parametrize(
    ("name", "types"),
    [
        ("POST /auth/register", {"ValidationErrorResponse"}),
        ("GET /stats/daily", {"ErrorResponse", "ValidationErrorResponse"}),
        ("POST /sessions", {"ErrorResponse", "ValidationErrorResponse"}),
    ],
)
def test_separates_kinds_of_422(name: str, types: set[str]) -> None:
    assert referenced(OPERATIONS[name]["responses"]["422"]) == types


def test_lists_all_error_codes() -> None:
    codes = SCHEMA["components"]["schemas"]["ErrorCode"]["enum"]

    assert codes == [code.value for code in ErrorCode]


def test_does_not_use_default_validation_schema() -> None:
    assert "HTTPValidationError" not in json.dumps(SCHEMA)
