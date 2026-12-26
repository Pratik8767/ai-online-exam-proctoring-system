"""The sample data must be complete, valid and safe to add twice."""

from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

import sample_exams
import seed
from app.models import Attempt, Exam, ExamStatus, Question, User, UserRole
from app.services import analytics_service, question_import_service, result_service


@pytest.fixture
def teacher(db: Session) -> User:
    """Add the demo accounts and all sample data."""
    seed.add_demo_data(db)
    teacher = seed.get_user(db, UserRole.TEACHER)
    assert sample_exams.add_sample_data(db, teacher, seed.get_user(db, UserRole.STUDENT))
    return teacher


def count(db: Session, model: type) -> int:
    return db.scalar(select(func.count()).select_from(model))


def test_sample_data_covers_every_exam_state(db: Session, teacher: User) -> None:
    exams = {exam.title: exam for exam in db.scalars(select(Exam))}
    published = [e for e in exams.values() if e.status == ExamStatus.RESULTS_PUBLISHED]
    assert len(exams) == 7
    assert len(published) == 5
    assert count(db, Attempt) == 60

    waiting = result_service.get_exam_results(db, exams["OS Unit Test 2"].id, teacher)
    assert waiting.has_ended
    assert sum(row.pending_count for row in waiting.rows) == sample_exams.UNMARKED_COUNT
    assert sum(row.needs_decision for row in waiting.rows) == 1

    demo_exam = exams["DBMS Demo Exam"]
    assert len({entry.question.type for entry in demo_exam.exam_questions}) == 5


def test_times_are_in_the_right_order(db: Session, teacher: User) -> None:
    for attempt in db.scalars(select(Attempt)):
        assert attempt.exam.starts_at <= attempt.started_at < attempt.submitted_at
        assert attempt.submitted_at <= attempt.deadline_at <= attempt.exam.ends_at


def test_demo_student_has_a_weak_topic(db: Session, teacher: User) -> None:
    student = seed.get_user(db, UserRole.STUDENT)
    analytics = analytics_service.get_student_analytics(db, student)
    assert "SQL joins" in [topic.topic for topic in analytics.topics if topic.is_weak]


def test_adding_twice_changes_nothing(db: Session, teacher: User) -> None:
    before = [count(db, model) for model in (User, Question, Exam, Attempt)]
    seed.add_demo_data(db)
    student = seed.get_user(db, UserRole.STUDENT)
    assert not sample_exams.add_sample_data(db, teacher, student)
    assert [count(db, model) for model in (User, Question, Exam, Attempt)] == before


def test_import_files_for_the_demo(db: Session, teacher: User) -> None:
    def import_file(name: str) -> tuple[int, int]:
        content = Path(sample_exams.DATA_FOLDER, name).read_bytes()
        report = question_import_service.import_questions(db, name, content, teacher)
        return report.imported_count, len(report.errors)

    assert import_file("import-demo.csv") == (4, 0)
    assert import_file("import-demo-with-errors.csv") == (0, 2)
