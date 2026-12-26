"""Shared helpers for tests that need an exam."""

from datetime import timedelta
from typing import Any

from fastapi.testclient import TestClient

from app.core.database import utc_now
from conftest import make_question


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


# The full paper: 4 + 4 + 2 + 3 + 5 = 18 marks.
PAPER = [
    ({"text": "Single", "options": [{"text": "7", "is_correct": True}, {"text": "5"}]}, 4, 1),
    (
        {
            "text": "Multiple",
            "type": "multiple_choice",
            "options": [
                {"text": "A", "is_correct": True},
                {"text": "B", "is_correct": True},
                {"text": "C"},
            ],
        },
        4,
        1,
    ),
    (
        {
            "text": "TrueFalse",
            "type": "true_false",
            "options": [{"text": "True", "is_correct": True}, {"text": "False"}],
        },
        2,
        0.5,
    ),
    (
        {
            "text": "Numerical",
            "type": "numerical",
            "numeric_answer": 2.5,
            "numeric_tolerance": 0.1,
        },
        3,
        1,
    ),
    (
        {
            "text": "Descriptive",
            "type": "descriptive",
            "model_answer": "secret model",
            "keywords": "secretword",
        },
        5,
        0,
    ),
]


def publish_paper(teacher: TestClient, subject_id: int, student_ids: list[int]) -> int:
    """Create and publish a live exam with one question of every type."""
    items = []
    for changes, marks, negative_marks in PAPER:
        question = teacher.post("/api/questions", json=make_question(subject_id, **changes)).json()
        items.append(
            {"question_id": question["id"], "marks": marks, "negative_marks": negative_marks}
        )
    exam_id = teacher.post("/api/exams", json=make_exam(subject_id)).json()["id"]
    path = f"/api/exams/{exam_id}"
    assert teacher.put(f"{path}/questions", json={"questions": items}).status_code == 200
    assert teacher.put(f"{path}/students", json={"student_ids": student_ids}).status_code == 200
    assert teacher.post(f"{path}/publish").status_code == 200
    return exam_id


class ExamTaker:
    """Takes an exam through the API, as the exam page does."""

    def __init__(self, client: TestClient, exam_id: int) -> None:
        self.client = client
        response = client.post("/api/attempts", json={"exam_id": exam_id, "has_consented": True})
        assert response.status_code == 201, response.text
        self.state = response.json()
        self.questions = {question["text"]: question for question in self.state["questions"]}
        self.path = f"/api/attempts/{self.state['id']}"

    def answer(self, text: str, options: list[str] | None = None, **values: Any) -> Any:
        """Save an answer. Options are given by their text."""
        question = self.questions[text]
        if options is not None:
            ids = {option["text"]: option["id"] for option in question["options"]}
            values["selected_option_ids"] = [ids[option] for option in options]
        body = {"session_token": self.state["session_token"]} | values
        return self.client.put(f"{self.path}/answers/{question['id']}", json=body)

    def submit(self) -> Any:
        body = {"session_token": self.state["session_token"]}
        return self.client.post(f"{self.path}/submit", json=body)

    def send_heartbeat(self) -> Any:
        body = {"session_token": self.state["session_token"]}
        return self.client.post(f"{self.path}/heartbeat", json=body)

    def report(self, violation_type: str) -> Any:
        body = {"session_token": self.state["session_token"], "type": violation_type}
        return self.client.post(f"{self.path}/violations", json=body)
