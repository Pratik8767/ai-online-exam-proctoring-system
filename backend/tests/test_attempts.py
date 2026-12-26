"""Exam-taking tests: start, resume, save, time limit and answer safety."""

from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core import scheduler
from app.core.database import utc_now
from app.models import Attempt, AttemptStatus, Exam, Subject, User, UserRole
from conftest import LoginAs
from exam_helpers import PAPER, ExamTaker, publish_paper

SECRET_FIELDS = {"is_correct", "numeric_answer", "numeric_tolerance", "model_answer", "keywords"}


@pytest.fixture
def exam_id(login_as: LoginAs, subject: Subject, users: dict[UserRole, User]) -> int:
    return publish_paper(login_as(UserRole.TEACHER), subject.id, [users[UserRole.STUDENT].id])


@pytest.fixture
def student(login_as: LoginAs) -> TestClient:
    return login_as(UserRole.STUDENT)


@pytest.fixture
def taker(student: TestClient, exam_id: int) -> ExamTaker:
    return ExamTaker(student, exam_id)


def resume(client: TestClient, exam_id: int):
    return client.post("/api/attempts/resume", json={"exam_id": exam_id})


def expire(db: Session) -> Attempt:
    """Move the deadline of the only attempt into the past."""
    attempt = db.query(Attempt).one()
    attempt.deadline_at = utc_now() - timedelta(seconds=1)
    db.commit()
    return attempt


def test_resume_returns_the_same_exam(taker: ExamTaker, student: TestClient, exam_id: int) -> None:
    taker.answer("Single", ["7"])
    taker.answer("Multiple", ["A", "C"], is_marked_for_review=True)
    taker.answer("Numerical", numeric_value=2.5)
    taker.answer("Descriptive", text_answer="My answer")

    state = resume(student, exam_id).json()

    assert state["id"] == taker.state["id"]
    assert state["deadline_at"] == taker.state["deadline_at"]
    assert state["questions"] == taker.state["questions"]
    answers = {answer["question_id"]: answer for answer in state["answers"]}
    multiple = answers[taker.questions["Multiple"]["id"]]
    assert len(multiple["selected_option_ids"]) == 2
    assert multiple["is_marked_for_review"] is True
    assert float(answers[taker.questions["Numerical"]["id"]]["numeric_value"]) == 2.5
    assert answers[taker.questions["Descriptive"]["id"]]["text_answer"] == "My answer"


def test_deadline_is_start_plus_duration(taker: ExamTaker, db: Session) -> None:
    attempt = db.query(Attempt).one()
    assert attempt.deadline_at - attempt.started_at == timedelta(minutes=60)
    assert 3590 < taker.state["seconds_remaining"] <= 3600


def test_deadline_is_never_after_closing_time(
    student: TestClient, exam_id: int, db: Session
) -> None:
    exam = db.get(Exam, exam_id)
    exam.ends_at = utc_now() + timedelta(minutes=10)
    db.commit()
    deadline = datetime.fromisoformat(ExamTaker(student, exam_id).state["deadline_at"])
    assert deadline == exam.ends_at


def test_student_never_receives_answers(
    taker: ExamTaker, student: TestClient, exam_id: int
) -> None:
    replies = [
        taker.state,
        resume(student, exam_id).json(),
        student.get("/api/exams/assigned").json(),
        taker.send_heartbeat().json(),
    ]
    text = str(replies)
    for word in SECRET_FIELDS | {"secret model", "secretword"}:
        assert word not in text


def test_question_order_is_random(taker: ExamTaker, db: Session, monkeypatch) -> None:
    attempt = db.query(Attempt).one()
    exam_order = [entry.question_id for entry in attempt.exam.exam_questions]
    assert sorted(attempt.question_order) == sorted(exam_order)
    db.delete(attempt)
    db.commit()
    shuffle = "app.services.attempt_service.random.shuffle"
    monkeypatch.setattr(shuffle, lambda items: items.reverse())
    state = ExamTaker(taker.client, attempt.exam_id).state
    assert [question["id"] for question in state["questions"]] == exam_order[::-1]


def test_start_rules(student: TestClient, exam_id: int, db: Session) -> None:
    body = {"exam_id": exam_id, "has_consented": False}
    assert student.post("/api/attempts", json=body).status_code == 400
    assert resume(student, exam_id).status_code == 404
    body["has_consented"] = True
    exam = db.get(Exam, exam_id)
    starts_at, ends_at = exam.starts_at, exam.ends_at

    exam.starts_at = utc_now() + timedelta(minutes=5)
    db.commit()
    assert "not opened" in student.post("/api/attempts", json=body).json()["detail"]
    exam.starts_at, exam.ends_at = starts_at, utc_now() - timedelta(seconds=1)
    db.commit()
    assert "closed" in student.post("/api/attempts", json=body).json()["detail"]

    exam.ends_at = ends_at
    db.commit()
    assert student.post("/api/attempts", json=body).status_code == 201
    assert student.post("/api/attempts", json=body).status_code == 409


def test_other_students_have_no_access(
    taker: ExamTaker, exam_id: int, login_as: LoginAs, client: TestClient
) -> None:
    new_user = {"full_name": "B", "email": "b@example.com", "password": "Welcome@1"}
    login_as(UserRole.ADMIN).post("/api/users", json=new_user | {"role": "student"})
    client.post("/api/auth/login", json=new_user)
    body = {"exam_id": exam_id, "has_consented": True}
    token = {"session_token": taker.state["session_token"]}

    assert client.post("/api/attempts", json=body).status_code == 404
    assert client.post(f"{taker.path}/heartbeat", json=token).status_code == 404
    assert client.put(f"{taker.path}/answers/1", json=token).status_code == 404
    assert client.post(f"{taker.path}/submit", json=token).status_code == 404


def test_invalid_answers_are_rejected(taker: ExamTaker) -> None:
    body = {"session_token": taker.state["session_token"], "selected_option_ids": [99999]}
    question_id = taker.questions["Single"]["id"]
    path = f"{taker.path}/answers/{question_id}"

    assert taker.client.put(path, json=body).status_code == 400
    assert taker.answer("Single", ["7", "5"]).status_code == 400
    assert taker.answer("Numerical", numeric_value="abc").status_code == 422
    assert taker.client.put(f"{taker.path}/answers/99999", json=body).status_code == 404


def test_older_tab_is_locked(taker: ExamTaker, student: TestClient, exam_id: int) -> None:
    resume(student, exam_id)

    for response in (taker.answer("Single", ["7"]), taker.submit()):
        assert response.status_code == 409
        assert response.json()["code"] == "session_replaced"


def test_no_answer_is_saved_after_the_deadline(taker: ExamTaker, db: Session) -> None:
    taker.answer("Single", ["7"])
    attempt = expire(db)

    response = taker.answer("Single", ["5"])

    assert response.status_code == 409
    assert response.json()["code"] == "attempt_closed"
    db.expire_all()
    assert attempt.status == AttemptStatus.AUTO_SUBMITTED
    assert attempt.submitted_at == attempt.deadline_at
    assert attempt.result.score == 4
    assert resume(taker.client, attempt.exam_id).json()["code"] == "attempt_closed"


def test_server_submits_when_browser_is_closed(taker: ExamTaker, db: Session) -> None:
    taker.answer("Single", ["7"])
    scheduler.submit_expired_once()
    db.expire_all()
    assert db.query(Attempt).one().status == AttemptStatus.IN_PROGRESS

    attempt = expire(db)
    scheduler.submit_expired_once()
    scheduler.submit_expired_once()

    db.expire_all()
    assert attempt.status == AttemptStatus.AUTO_SUBMITTED
    assert attempt.result.score == 4


def test_submit_twice_changes_nothing(taker: ExamTaker, db: Session) -> None:
    assert taker.submit().json()["status"] == "submitted"
    submitted_at = db.query(Attempt).one().submitted_at

    assert taker.submit().status_code == 200

    db.expire_all()
    assert db.query(Attempt).one().submitted_at == submitted_at
    assert taker.answer("Single", ["7"]).json()["code"] == "attempt_closed"


def test_dashboard_shows_attempt(taker: ExamTaker, student: TestClient) -> None:
    exam = student.get("/api/exams/assigned").json()[0]
    assert (exam["attempt_id"], exam["attempt_status"]) == (taker.state["id"], "in_progress")
    assert exam["question_count"] == len(PAPER)
