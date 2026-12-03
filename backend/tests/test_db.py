from sqlmodel import text

from app.db import get_session


def test_session_connects_to_database() -> None:
    for session in get_session():
        assert session.scalar(text("SELECT 1")) == 1
