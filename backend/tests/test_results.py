"""Grading, review, ranking and scorecard tests."""

from datetime import timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.models import Exam, Result, Subject, User, UserRole
from app.schemas.result import QuestionMarks, StudentResult
from app.services.result_service import set_ranks
from app.services.scorecard_service import create_scorecard
from conftest import LoginAs
from exam_helpers import ExamTaker, publish_paper


@pytest.fixture
def teacher(login_as: LoginAs) -> TestClient:
    return login_as(UserRole.TEACHER)


@pytest.fixture
def taker(
    teacher: TestClient, login_as: LoginAs, subject: Subject, users: dict[UserRole, User]
) -> ExamTaker:
    exam_id = publish_paper(teacher, subject.id, [users[UserRole.STUDENT].id])
    return ExamTaker(login_as(UserRole.STUDENT), exam_id)


def get_marks(teacher: TestClient, taker: ExamTaker) -> dict[str, float | None]:
    """Return the awarded marks by question text."""
    sheet = teacher.get(f"/api/reviews/attempts/{taker.state['id']}").json()
    return {
        answer["text"]: None if answer["awarded_marks"] is None else float(answer["awarded_marks"])
        for answer in sheet["answers"]
    }


def set_marks(teacher: TestClient, taker: ExamTaker, question: str, marks: float):
    question_id = taker.questions[question]["id"]
    path = f"/api/reviews/attempts/{taker.state['id']}/questions/{question_id}"
    return teacher.put(path, json={"marks": marks})


def get_exam_path(teacher: TestClient) -> str:
    return f"/api/results/exams/{teacher.get('/api/exams').json()[0]['id']}"


def test_hand_calculated_paper(teacher: TestClient, taker: ExamTaker) -> None:
    """4 (correct) - 1 (partly correct) + 0 (skipped) + 3 (within tolerance) + 3.5 = 9.5 / 18."""
    taker.answer("Single", ["7"])
    taker.answer("Multiple", ["A"])
    taker.answer("Numerical", numeric_value=2.6)
    taker.answer("Descriptive", text_answer="My answer")
    taker.submit()

    assert get_marks(teacher, taker) == {
        "Single": 4, "Multiple": -1, "TrueFalse": 0, "Numerical": 3, "Descriptive": None,
    }  # fmt: skip
    sheet = set_marks(teacher, taker, "Descriptive", 3.5).json()
    assert (float(sheet["score"]), float(sheet["max_score"])) == (9.5, 18)

    results = teacher.post(f"{get_exam_path(teacher)}/publish").json()

    row = results["rows"][0]
    assert (row["percentage"], row["is_passed"], row["rank"]) == ("52.78", True, 1)
    result = taker.client.get(f"/api/results/{taker.state['id']}").json()
    assert (float(result["score"]), result["rank"], result["ranked_count"]) == (9.5, 1, 1)
    assert sum(float(question["awarded_marks"]) for question in result["questions"]) == 9.5


def test_all_wrong_gives_negative_score_but_zero_percent(
    teacher: TestClient, taker: ExamTaker
) -> None:
    taker.answer("Single", ["5"])
    taker.answer("Multiple", ["A", "B", "C"])
    taker.answer("TrueFalse", ["False"])
    taker.answer("Numerical", numeric_value=2.61)
    taker.submit()

    row = teacher.get(get_exam_path(teacher)).json()["rows"][0]
    assert (float(row["score"]), float(row["percentage"]), row["is_passed"]) == (-3.5, 0, False)


def test_all_correct_and_cleared_answers(teacher: TestClient, taker: ExamTaker) -> None:
    taker.answer("Single", ["5"])
    taker.answer("Single", [])
    taker.answer("Multiple", ["B", "A"])
    taker.answer("TrueFalse", ["True"])
    taker.answer("Descriptive", text_answer="   ")
    taker.submit()

    assert get_marks(teacher, taker) == {
        "Single": 0, "Multiple": 4, "TrueFalse": 2, "Numerical": 0, "Descriptive": 0,
    }  # fmt: skip


def test_marking_rules(teacher: TestClient, taker: ExamTaker) -> None:
    taker.answer("Single", ["7"])
    taker.answer("Descriptive", text_answer="My answer")
    assert teacher.get(f"/api/reviews/attempts/{taker.state['id']}").status_code == 409
    taker.submit()

    assert set_marks(teacher, taker, "Descriptive", 5.5).status_code == 400
    assert set_marks(teacher, taker, "Descriptive", -1).status_code == 422
    assert set_marks(teacher, taker, "Single", 1).status_code == 400
    assert set_marks(teacher, taker, "Numerical", 1).status_code == 404
    assert set_marks(teacher, taker, "Descriptive", 5).status_code == 200


def test_publish_rules(teacher: TestClient, taker: ExamTaker) -> None:
    path = get_exam_path(teacher)
    result_path = f"/api/results/{taker.state['id']}"
    taker.answer("Descriptive", text_answer="My answer")
    assert "still taking" in teacher.post(f"{path}/publish").json()["detail"]
    taker.submit()
    assert "need marks" in teacher.post(f"{path}/publish").json()["detail"]
    set_marks(teacher, taker, "Descriptive", 2)
    assert taker.client.get(result_path).status_code == 404
    assert taker.client.get(f"{result_path}/scorecard").status_code == 404

    assert teacher.post(f"{path}/publish").status_code == 200

    assert taker.client.get(result_path).status_code == 200
    assert set_marks(teacher, taker, "Descriptive", 3).status_code == 409
    assert teacher.post(f"{path}/publish").status_code == 409
    assert taker.client.get("/api/exams/assigned").json()[0]["results_published"] is True


def test_open_exam_waits_for_absent_students(
    teacher: TestClient, login_as: LoginAs, taker: ExamTaker, db: Session
) -> None:
    exam = db.query(Exam).one()
    new_user = {"full_name": "B", "email": "b@example.com", "password": "Welcome@1"}
    other = login_as(UserRole.ADMIN).post("/api/users", json=new_user | {"role": "student"}).json()
    student_ids = [other["id"], exam.assignments[0].student_id]
    teacher.put(f"/api/exams/{exam.id}/students", json={"student_ids": student_ids})
    taker.submit()
    path = f"/api/results/exams/{exam.id}/publish"
    assert "still open" in teacher.post(path).json()["detail"]

    exam.ends_at = utc_now() - timedelta(seconds=1)
    db.commit()

    rows = teacher.post(path).json()["rows"]
    assert [row["rank"] for row in rows] == [1, None]
    assert rows[1]["attempt_id"] is None


def test_equal_scores_share_a_rank() -> None:
    results = [Result(score=Decimal(score)) for score in ("5", "9", "9", "-1")]
    set_ranks(results)
    assert [result.rank for result in results] == [3, 1, 1, 4]


def test_other_teacher_has_no_access(
    teacher: TestClient, other_teacher: TestClient, taker: ExamTaker
) -> None:
    taker.answer("Descriptive", text_answer="My answer")
    taker.submit()
    path = get_exam_path(teacher)
    assert other_teacher.get(path).status_code == 404
    assert other_teacher.post(f"{path}/publish").status_code == 404
    assert other_teacher.get(f"/api/reviews/attempts/{taker.state['id']}").status_code == 404
    assert set_marks(other_teacher, taker, "Descriptive", 1).status_code == 404


def test_scorecard_download(teacher: TestClient, taker: ExamTaker) -> None:
    taker.submit()
    teacher.post(f"{get_exam_path(teacher)}/publish")
    response = taker.client.get(f"/api/results/{taker.state['id']}/scorecard")
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_scorecard_accepts_special_and_long_text() -> None:
    questions = [
        QuestionMarks(text="Is <b>a & b</i> < c? " * 100, max_marks=1, awarded_marks=-1)
    ] * 60
    result = StudentResult(
        attempt_id=1, exam_title="<A> & B", subject_name="C", student_name="D <e>",
        submitted_at=utc_now(), score=-60, max_score=60, percentage=0, pass_percentage=40,
        is_passed=False, is_disqualified=False, rank=None, ranked_count=0, questions=questions,
    )  # fmt: skip
    assert create_scorecard(result).startswith(b"%PDF")
