"""Question bank tests."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.models import Subject, UserRole
from conftest import LoginAs, make_question

TRUE_FALSE = [{"text": "True", "is_correct": True}, {"text": "False"}]


@pytest.fixture
def teacher(login_as: LoginAs) -> TestClient:
    return login_as(UserRole.TEACHER)


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {
            "type": "multiple_choice",
            "options": [
                {"text": "A", "is_correct": True},
                {"text": "B", "is_correct": True},
                {"text": "C"},
            ],
        },
        {"type": "true_false", "options": TRUE_FALSE},
        {"type": "numerical", "numeric_answer": "-2.5"},
        {"type": "descriptive", "model_answer": "Seven", "keywords": "OSI, layer , osi"},
    ],
)
def test_every_type_can_be_created(
    teacher: TestClient, subject: Subject, changes: dict[str, Any]
) -> None:
    response = teacher.post("/api/questions", json=make_question(subject.id, **changes))

    assert response.status_code == 201
    question = response.json()
    if question["type"] == "numerical":
        assert float(question["numeric_answer"]) == -2.5
        assert float(question["numeric_tolerance"]) == 0
        assert question["options"] == []
    if question["type"] == "descriptive":
        assert question["keywords"] == "osi, layer"


@pytest.mark.parametrize(
    "changes",
    [
        {"text": "  "},
        {"options": [{"text": "7", "is_correct": True}]},
        {"options": [{"text": "7"}, {"text": "5"}]},
        {"options": [{"text": "7", "is_correct": True}, {"text": "5", "is_correct": True}]},
        {"options": [{"text": "7", "is_correct": True}, {"text": " 7 "}]},
        {"options": [{"text": str(n), "is_correct": n == 0} for n in range(7)]},
        {"type": "multiple_choice", "options": [{"text": "A"}, {"text": "B"}]},
        {"type": "true_false"},
        {"type": "numerical"},
        {"type": "numerical", "numeric_answer": "NaN"},
        {"type": "numerical", "numeric_answer": 1, "numeric_tolerance": -1},
        {"type": "descriptive", "model_answer": " "},
        {"type": "essay"},
    ],
)
def test_invalid_question_is_rejected(
    teacher: TestClient, subject: Subject, changes: dict[str, Any]
) -> None:
    response = teacher.post("/api/questions", json=make_question(subject.id, **changes))
    assert response.status_code == 422


def test_unknown_subject_is_rejected(teacher: TestClient) -> None:
    assert teacher.post("/api/questions", json=make_question(999)).status_code == 404


def test_edit_replaces_options(teacher: TestClient, subject: Subject) -> None:
    question_id = teacher.post("/api/questions", json=make_question(subject.id)).json()["id"]
    changes = make_question(subject.id, type="true_false", options=TRUE_FALSE)

    assert teacher.put(f"/api/questions/{question_id}", json=changes).status_code == 200

    saved = teacher.get("/api/questions").json()["items"][0]
    assert [option["text"] for option in saved["options"]] == ["True", "False"]


def test_only_owner_can_change_question(
    teacher: TestClient, other_teacher: TestClient, subject: Subject
) -> None:
    data = make_question(subject.id)
    question_id = teacher.post("/api/questions", json=data).json()["id"]
    path = f"/api/questions/{question_id}"

    assert other_teacher.get("/api/questions").json()["total"] == 1
    assert other_teacher.get("/api/questions?only_mine=true").json()["total"] == 0
    assert other_teacher.put(path, json=data).status_code == 403
    assert other_teacher.delete(path).status_code == 403
    assert teacher.delete(path).status_code == 204
    assert teacher.get("/api/questions").json()["total"] == 0


def test_filters_and_pages(teacher: TestClient, subject: Subject) -> None:
    for number in range(5):
        difficulty = "hard" if number == 0 else "easy"
        data = make_question(subject.id, text=f"Question {number}", difficulty=difficulty)
        teacher.post("/api/questions", json=data)

    page = teacher.get("/api/questions?page=2&page_size=2").json()
    assert page["total"] == 5
    assert [item["text"] for item in page["items"]] == ["Question 2", "Question 1"]
    assert teacher.get("/api/questions?difficulty=hard").json()["total"] == 1
    assert teacher.get("/api/questions?search=QUESTION 3").json()["total"] == 1
    assert teacher.get("/api/questions?type=numerical").json()["total"] == 0
    assert teacher.get("/api/questions?subject_id=999").json()["total"] == 0
