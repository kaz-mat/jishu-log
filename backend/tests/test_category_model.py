import pytest
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app.models import Category, User


def make_user(session: Session, email: str) -> int:
    user = User(email=email, password_hash="hashed", timezone="Asia/Tokyo")
    session.add(user)
    session.commit()
    assert user.id is not None
    return user.id


@pytest.fixture
def user_id(session: Session) -> int:
    return make_user(session, "user@example.com")


def add_category(session: Session, user_id: int, name: str) -> Category:
    category = Category(user_id=user_id, name=name)
    session.add(category)
    session.commit()
    session.refresh(category)
    return category


def test_saves_category_with_defaults(session: Session, user_id: int) -> None:
    category = add_category(session, user_id, "Statistics")

    assert category.id is not None
    assert category.description is None
    assert category.color == "#94A3B8"
    assert category.is_archived is False
    assert category.created_at.utcoffset() is not None
    assert category.updated_at.utcoffset() is not None


def test_refreshes_updated_at_on_change(session: Session, user_id: int) -> None:
    category = add_category(session, user_id, "Statistics")
    created_at, updated_at = category.created_at, category.updated_at

    category.is_archived = True
    session.commit()
    session.refresh(category)

    assert category.updated_at > updated_at
    assert category.created_at == created_at


def test_rejects_same_name_for_same_user(session: Session, user_id: int) -> None:
    add_category(session, user_id, "Statistics")

    with pytest.raises(IntegrityError):
        add_category(session, user_id, "Statistics")


def test_allows_same_name_for_another_user(session: Session, user_id: int) -> None:
    other_id = make_user(session, "other@example.com")
    add_category(session, user_id, "Statistics")

    assert add_category(session, other_id, "Statistics").id is not None


def test_distinguishes_letter_case(session: Session, user_id: int) -> None:
    add_category(session, user_id, "Math")

    assert add_category(session, user_id, "math").id is not None


def test_rejects_unknown_user(session: Session) -> None:
    with pytest.raises(IntegrityError):
        add_category(session, -1, "Statistics")
