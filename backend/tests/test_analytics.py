"""Analytics tests with hand-calculated values."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Subject, User, UserRole
from app.services.analytics_service import count_score_bands, find_difficulty
from conftest import PASSWORD, LoginAs, login
from exam_helpers import ExamTaker, publish_paper


@pytest.fixture
def teacher(login_as: LoginAs) -> TestClient:
    return login_as(UserRole.TEACHER)


@pytest.fixture
def takers(
    teacher: TestClient, login_as: LoginAs, subject: Subject, users: dict[UserRole, User]
) -> list[ExamTaker]:
    """Two students. The first gets 13 / 18 (72.22%), the second -1 / 18 (0%)."""
    student, admin = login_as(UserRole.STUDENT), login_as(UserRole.ADMIN)
    new_user = {"full_name": "B", "email": "b@example.com", "password": PASSWORD}
    other_id = admin.post("/api/users", json=new_user | {"role": "student"}).json()["id"]
    login(admin, "b@example.com", PASSWORD)
    exam_id = publish_paper(teacher, subject.id, [users[UserRole.STUDENT].id, other_id])
    first, second = ExamTaker(student, exam_id), ExamTaker(admin, exam_id)
    first.answer("Single", ["7"])
    first.answer("Multiple", ["A", "B"])
    first.answer("TrueFalse", ["True"])
    first.answer("Numerical", numeric_value=2.5)
    second.answer("Single", ["5"])
    first.submit()
    second.submit()
    return [first, second]


def get_exam_id(teacher: TestClient) -> int:
    return teacher.get("/api/exams").json()[0]["id"]


def test_exam_analytics(teacher: TestClient, takers: list[ExamTaker]) -> None:
    analytics = teacher.get(f"/api/analytics/exams/{get_exam_id(teacher)}").json()

    assert (analytics["attempt_count"], analytics["average_percentage"]) == (2, 36.1)
    assert analytics["pass_rate"] == 50
    assert [band["student_count"] for band in analytics["score_bands"]] == [1, 0, 0, 1, 0]
    questions = {question["text"]: question for question in analytics["questions"]}
    assert questions["Single"]["average_percentage"] == 50
    assert questions["Single"]["actual_difficulty"] == "medium"
    assert questions["Descriptive"]["actual_difficulty"] == "hard"


def test_unmarked_answers_are_not_counted(
    teacher: TestClient, login_as: LoginAs, subject: Subject, users: dict[UserRole, User]
) -> None:
    exam_id = publish_paper(teacher, subject.id, [users[UserRole.STUDENT].id])
    path = f"/api/analytics/exams/{exam_id}"
    assert teacher.get(path).json()["average_percentage"] is None
    taker = ExamTaker(login_as(UserRole.STUDENT), exam_id)
    taker.answer("Descriptive", text_answer="secret model")
    taker.submit()

    analytics = teacher.get(path).json()
    assert analytics["pending_count"] == 1
    assert analytics["questions"][-1]["average_percentage"] is None

    sheet = teacher.get(f"/api/reviews/attempts/{taker.state['id']}").json()
    answer = sheet["answers"][-1]
    # The words are the same (70%) but the keyword is missing (0%): 3.5 of 5 marks.
    assert (float(answer["suggested_marks"]), answer["awarded_marks"]) == (3.5, None)
    assert "still need marks" in teacher.post(f"/api/results/exams/{exam_id}/publish").text


def test_student_analytics_use_published_results_only(
    teacher: TestClient, takers: list[ExamTaker], login_as: LoginAs
) -> None:
    first, second = takers
    assert first.client.get("/api/analytics/me").json() == {"scores": [], "topics": []}
    teacher.post(f"/api/results/exams/{get_exam_id(teacher)}/publish")

    analytics = first.client.get("/api/analytics/me").json()
    assert [score["percentage"] for score in analytics["scores"]] == [72.22]
    topic = analytics["topics"][0]
    assert (topic["question_count"], topic["percentage"], topic["is_weak"]) == (5, 72.2, False)
    weak = second.client.get("/api/analytics/me").json()["topics"][0]
    assert (weak["percentage"], weak["is_weak"]) == (0, True)

    overview = login_as(UserRole.ADMIN).get("/api/analytics/overview").json()
    assert (overview["exam_count"], overview["attempt_count"]) == (1, 2)
    assert (overview["average_percentage"], overview["pass_rate"]) == (36.1, 50)
    assert overview["subjects"][0]["average_percentage"] == 36.1


def test_disqualified_attempt_is_left_out(teacher: TestClient, takers: list[ExamTaker]) -> None:
    path = f"/api/reviews/attempts/{takers[1].state['id']}/decision"
    teacher.put(path, json={"decision": "disqualified", "note": "Phone"})
    analytics = teacher.get(f"/api/analytics/exams/{get_exam_id(teacher)}").json()
    assert (analytics["attempt_count"], analytics["average_percentage"]) == (1, 72.2)


def test_empty_system(login_as: LoginAs, db: Session) -> None:
    overview = login_as(UserRole.ADMIN).get("/api/analytics/overview").json()
    assert overview["average_percentage"] is None
    assert [item["count"] for item in overview["violations"]] == [0] * 5


def test_other_teacher_has_no_access(other_teacher: TestClient, takers: list[ExamTaker]) -> None:
    exam_id = takers[0].client.get("/api/exams/assigned").json()[0]["id"]
    assert other_teacher.get(f"/api/analytics/exams/{exam_id}").status_code == 404


def test_limits() -> None:
    bands = count_score_bands([0, 19.99, 20, 79.9, 80, 100])
    assert [band.student_count for band in bands] == [2, 1, 0, 1, 2]
    assert [find_difficulty(value) for value in (70, 69.9, 40, 39.9)] == [
        "easy", "medium", "medium", "hard",
    ]  # fmt: skip
