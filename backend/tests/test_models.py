import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.models import User


def make_user(email: str = "user@example.com") -> User:
    return User(email=email, password_hash="hashed", timezone="Asia/Tokyo")


def test_saves_user(session: Session) -> None:
    session.add(make_user())
    session.commit()

    user = session.exec(select(User)).one()

    assert user.id is not None
    assert user.email == "user@example.com"
    assert user.timezone == "Asia/Tokyo"
    assert user.created_at.utcoffset() is not None


def test_rejects_duplicate_email(session: Session) -> None:
    session.add(make_user())
    session.commit()
    session.add(make_user())

    with pytest.raises(IntegrityError):
        session.commit()
