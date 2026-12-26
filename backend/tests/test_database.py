"""Checks of the database design."""

from datetime import datetime, timezone

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.core.database import engine
from app.models import Question, User, UserRole

EXPECTED_TABLES = {
    "users", "subjects", "questions", "options", "exams", "exam_questions",
    "exam_assignments", "attempts", "answers", "violations", "results", "certificates",
}  # fmt: skip


def test_all_tables_exist() -> None:
    assert set(inspect(engine).get_table_names()) == EXPECTED_TABLES


def test_foreign_keys_are_enforced(db: Session) -> None:
    db.add(
        Question(
            subject_id=999, created_by=999, topic="A", difficulty="easy", type="numerical", text="A"
        )
    )
    with pytest.raises(IntegrityError):
        db.commit()


def test_times_are_returned_in_utc(db: Session, users: dict[UserRole, User]) -> None:
    db.expire_all()
    user = db.get(User, users[UserRole.ADMIN].id)
    assert user.created_at.tzinfo == timezone.utc


def test_time_without_timezone_is_rejected(db: Session, users: dict[UserRole, User]) -> None:
    users[UserRole.ADMIN].created_at = datetime(2026, 1, 1)
    with pytest.raises(StatementError):
        db.commit()
