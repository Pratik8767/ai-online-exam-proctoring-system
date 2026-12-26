"""Exam creation, assignment and publishing tests."""

from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.models import Attempt, Exam, Subject, User, UserRole
from conftest import LoginAs, make_question

Users = dict[UserRole, User]


def make_exam(subject_id: int, **changes: Any) -> dict[str, Any]:
    now = utc_now()
    exam = {
        "title": "Unit test 1",
        "subject_id": subject_id,
        "starts_at": (now - timedelta(minutes=1)).isoformat(),
        "ends_at": (now + timedelta(hours=2)).isoformat(),
        "duration_minutes": 60,
        "pass_percentage": 40,
    }
    return exam | changes


@pytest.fixture
def teacher(login_as: LoginAs) -> TestClient:
    return login_as(UserRole.TEACHER)


@pytest.fixture
def exam_path(teacher: TestClient, subject: Subject) -> str:
    """An empty draft exam."""
    exam = teacher.post("/api/exams", json=make_exam(subject.id)).json()
    return f"/api/exams/{exam['id']}"


@pytest.fixture
def question_id(teacher: TestClient, subject: Subject) -> int:
    return teacher.post("/api/questions", json=make_question(subject.id)).json()["id"]


@pytest.fixture
def published_path(teacher: TestClient, exam_path: str, question_id: int, users: Users) -> str:
    """A published exam with one question and one student."""
    add_question(teacher, exam_path, question_id)
    add_students(teacher, exam_path, users[UserRole.STUDENT].id)
    assert teacher.post(f"{exam_path}/publish").status_code == 200
    return exam_path


def add_question(client: TestClient, path: str, question_id: int, **changes: Any) -> Any:
    item = {"question_id": question_id, "marks": 4, "negative_marks": 1} | changes
    return client.put(f"{path}/questions", json={"questions": [item]})


def add_students(client: TestClient, path: str, *student_ids: int) -> Any:
    return client.put(f"{path}/students", json={"student_ids": student_ids})


def start_attempt(db: Session, exam_path: str, student: User) -> None:
    now = utc_now()
    db.add(
        Attempt(
            exam_id=int(exam_path.split("/")[-1]),
            student_id=student.id,
            consent_at=now,
            started_at=now,
            deadline_at=now + timedelta(hours=1),
            question_order=[],
            session_token="token",
        )
    )
    db.commit()


@pytest.mark.parametrize(
    "changes",
    [
        {"title": " "},
        {"duration_minutes": 0},
        {"duration_minutes": 180},
        {"pass_percentage": 101},
        {"ends_at": (utc_now() - timedelta(days=1)).isoformat()},
        {"starts_at": "2030-01-01T10:00:00", "ends_at": "2030-01-01T12:00:00"},
    ],
)
def test_invalid_exam_is_rejected(
    teacher: TestClient, subject: Subject, changes: dict[str, Any]
) -> None:
    response = teacher.post("/api/exams", json=make_exam(subject.id, **changes))
    assert response.status_code == 422


def test_only_assigned_student_sees_published_exam(
    teacher: TestClient,
    login_as: LoginAs,
    exam_path: str,
    question_id: int,
    users: Users,
) -> None:
    admin, student = login_as(UserRole.ADMIN), login_as(UserRole.STUDENT)
    new_user = {"full_name": "B", "email": "b@example.com", "password": "Welcome@1"}
    other_id = admin.post("/api/users", json=new_user | {"role": "student"}).json()["id"]
    add_question(teacher, exam_path, question_id)
    add_students(teacher, exam_path, users[UserRole.STUDENT].id)
    assert student.get("/api/exams/assigned").json() == []

    teacher.post(f"{exam_path}/publish")

    exams = student.get("/api/exams/assigned").json()
    assert len(exams) == 1
    assert (exams[0]["timing"], float(exams[0]["total_marks"])) == ("live", 4)
    assert "questions" not in exams[0]

    add_students(teacher, exam_path, other_id)
    assert student.get("/api/exams/assigned").json() == []


def test_incomplete_exam_cannot_be_published(
    teacher: TestClient, exam_path: str, question_id: int, users: Users
) -> None:
    response = teacher.post(f"{exam_path}/publish")
    assert (response.status_code, "question" in response.json()["detail"]) == (400, True)

    add_question(teacher, exam_path, question_id)
    response = teacher.post(f"{exam_path}/publish")
    assert (response.status_code, "student" in response.json()["detail"]) == (400, True)


def test_ended_exam_cannot_be_published(
    teacher: TestClient, exam_path: str, question_id: int, subject: Subject, users: Users
) -> None:
    add_question(teacher, exam_path, question_id)
    add_students(teacher, exam_path, users[UserRole.STUDENT].id)
    past = {
        "starts_at": (utc_now() - timedelta(hours=3)).isoformat(),
        "ends_at": (utc_now() - timedelta(hours=1)).isoformat(),
    }
    assert teacher.put(exam_path, json=make_exam(subject.id, **past)).status_code == 200

    assert teacher.post(f"{exam_path}/publish").status_code == 400


def test_question_rules(
    teacher: TestClient, exam_path: str, question_id: int, login_as: LoginAs, subject: Subject
) -> None:
    other = login_as(UserRole.ADMIN).post("/api/subjects", json={"name": "X", "code": "X"}).json()
    wrong_subject = teacher.post("/api/questions", json=make_question(other["id"])).json()["id"]
    descriptive = make_question(subject.id, type="descriptive", model_answer="A")
    descriptive_id = teacher.post("/api/questions", json=descriptive).json()["id"]
    twice = [{"question_id": question_id, "marks": 1}] * 2

    assert add_question(teacher, exam_path, question_id, marks=0).status_code == 422
    assert add_question(teacher, exam_path, question_id, negative_marks=5).status_code == 422
    assert add_question(teacher, exam_path, 999).status_code == 404
    assert add_question(teacher, exam_path, wrong_subject).status_code == 400
    assert add_question(teacher, exam_path, descriptive_id).status_code == 400
    assert teacher.put(f"{exam_path}/questions", json={"questions": twice}).status_code == 400
    assert teacher.get(exam_path).json()["questions"] == []


def test_saving_the_same_lists_again_works(
    teacher: TestClient, exam_path: str, question_id: int, users: Users
) -> None:
    student_id = users[UserRole.STUDENT].id
    for marks in (4, 2.5):
        assert add_question(teacher, exam_path, question_id, marks=marks).status_code == 200
        assert add_students(teacher, exam_path, student_id).status_code == 200

    exam = teacher.get(exam_path).json()
    assert float(exam["total_marks"]) == 2.5
    assert exam["student_ids"] == [student_id]


def test_only_active_students_can_be_assigned(
    teacher: TestClient, login_as: LoginAs, exam_path: str, users: Users
) -> None:
    student_id = users[UserRole.STUDENT].id
    assert add_students(teacher, exam_path, users[UserRole.ADMIN].id).status_code == 404
    login_as(UserRole.ADMIN).patch(f"/api/users/{student_id}", json={"is_active": False})

    assert add_students(teacher, exam_path, student_id).status_code == 404
    assert teacher.get("/api/exams/student-choices").json() == []


def test_other_teacher_cannot_reach_exam(
    other_teacher: TestClient, exam_path: str, subject: Subject
) -> None:
    assert other_teacher.get("/api/exams").json() == []
    assert other_teacher.get(exam_path).status_code == 404
    assert other_teacher.put(exam_path, json=make_exam(subject.id)).status_code == 404
    assert other_teacher.delete(exam_path).status_code == 404
    assert add_question(other_teacher, exam_path, 1).status_code == 404
    assert add_students(other_teacher, exam_path, 1).status_code == 404
    assert other_teacher.post(f"{exam_path}/publish").status_code == 404
    assert other_teacher.post(f"{exam_path}/unpublish").status_code == 404


def test_published_exam_is_locked_until_moved_to_draft(
    teacher: TestClient, published_path: str, question_id: int, subject: Subject
) -> None:
    changed = make_exam(subject.id, title="Changed")
    assert teacher.put(published_path, json=changed).status_code == 409
    assert add_question(teacher, published_path, question_id).status_code == 409
    assert teacher.delete(published_path).status_code == 409
    assert add_students(teacher, published_path).status_code == 400

    assert teacher.post(f"{published_path}/unpublish").status_code == 200

    assert teacher.put(published_path, json=changed).json()["title"] == "Changed"
    assert teacher.delete(published_path).status_code == 204


def test_started_exam_is_locked(
    teacher: TestClient,
    db: Session,
    published_path: str,
    question_id: int,
    subject: Subject,
    users: Users,
) -> None:
    start_attempt(db, published_path, users[UserRole.STUDENT])

    assert teacher.post(f"{published_path}/unpublish").status_code == 409
    assert add_students(teacher, published_path, users[UserRole.TEACHER].id).status_code == 409
    question_path = f"/api/questions/{question_id}"
    assert teacher.put(question_path, json=make_question(subject.id)).status_code == 409


def test_used_question_keeps_type_and_is_only_hidden(
    teacher: TestClient, exam_path: str, question_id: int, subject: Subject
) -> None:
    add_question(teacher, exam_path, question_id)
    path = f"/api/questions/{question_id}"
    other_type = make_question(subject.id, type="numerical", numeric_answer=7)

    assert teacher.put(path, json=other_type).status_code == 409
    assert teacher.put(path, json=make_question(subject.id, text="Fixed?")).status_code == 200
    assert teacher.delete(path).status_code == 204

    assert teacher.get("/api/questions").json()["total"] == 0
    assert teacher.get(exam_path).json()["questions"][0]["text"] == "Fixed?"


def test_subject_is_fixed_while_exam_has_questions(
    teacher: TestClient, login_as: LoginAs, exam_path: str, question_id: int
) -> None:
    other = login_as(UserRole.ADMIN).post("/api/subjects", json={"name": "X", "code": "X"}).json()
    add_question(teacher, exam_path, question_id)
    assert teacher.put(exam_path, json=make_exam(other["id"])).status_code == 409


def test_times_are_returned_with_timezone(
    db: Session, teacher: TestClient, exam_path: str
) -> None:
    db.expire_all()
    assert teacher.get(exam_path).json()["starts_at"].endswith("Z")
    assert db.query(Exam).count() == 1
