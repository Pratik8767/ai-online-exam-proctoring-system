"""Excel and CSV import tests."""

import csv
import io
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from openpyxl import Workbook

from app.models import Subject, UserRole
from app.services.question_file_service import COLUMNS, MAX_FILE_BYTES
from conftest import LoginAs

ROW = {
    "subject_code": "cn", "topic": "Basics", "difficulty": "Easy", "type": "single_choice",
    "question": "Pick B", "option_a": 4.0, "option_b": 8, "correct_answer": "b",
}  # fmt: skip


@pytest.fixture
def teacher(login_as: LoginAs, subject: Subject) -> TestClient:
    return login_as(UserRole.TEACHER)


def upload(client: TestClient, name: str, content: bytes) -> Response:
    return client.post("/api/questions/import", files={"file": (name, content)})


def make_excel(*rows: dict[str, Any]) -> bytes:
    workbook = Workbook()
    workbook.active.append(COLUMNS)
    for row in rows:
        workbook.active.append([row.get(column) for column in COLUMNS])
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def make_csv(*rows: dict[str, Any]) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


@pytest.mark.parametrize("file_type", ["xlsx", "csv"])
def test_template_can_be_imported_as_it_is(teacher: TestClient, file_type: str) -> None:
    template = teacher.get(f"/api/questions/import-template?format={file_type}")
    assert template.status_code == 200

    report = upload(teacher, f"questions.{file_type}", template.content).json()

    assert report == {"imported_count": 5, "errors": []}
    questions = teacher.get("/api/questions").json()["items"]
    assert len({question["type"] for question in questions}) == 5


def test_excel_values_are_read_correctly(teacher: TestClient) -> None:
    true_false = ROW | {"question": "TF", "type": "true_false", "correct_answer": True}
    several = ROW | {"question": "M", "type": "multiple_choice", "correct_answer": "A; B"}
    number = ROW | {"question": "N", "type": "numerical", "correct_answer": 2.5, "tolerance": 0.1}

    report = upload(teacher, "q.xlsx", make_excel(ROW, {}, true_false, several, number)).json()

    assert report == {"imported_count": 4, "errors": []}
    items = {item["text"]: item for item in teacher.get("/api/questions").json()["items"]}
    answers = {
        text: [(option["text"], option["is_correct"]) for option in item["options"]]
        for text, item in items.items()
    }
    assert answers["Pick B"] == [("4", False), ("8", True)]
    assert answers["TF"] == [("True", True), ("False", False)]
    assert answers["M"] == [("4", True), ("8", True)]
    assert float(items["N"]["numeric_answer"]) == 2.5


def test_one_bad_row_stops_everything_and_all_are_listed(teacher: TestClient) -> None:
    rows = [
        ROW,
        ROW | {"question": "Q3", "subject_code": "XX"},
        ROW | {"question": "Q4", "correct_answer": "C"},
        ROW | {"question": "Q5", "type": "numerical", "correct_answer": "many"},
        ROW | {"question": "Q6", "type": "unknown"},
        ROW | {"question": "PICK b"},
        ROW | {"question": "Q8", "type": "true_false", "correct_answer": "yes"},
        ROW | {"question": ""},
    ]

    report = upload(teacher, "q.xlsx", make_excel(*rows)).json()

    assert report["imported_count"] == 0
    assert [error["row"] for error in report["errors"]] == [3, 4, 5, 6, 7, 8, 9]
    assert all(error["message"] for error in report["errors"])
    assert report["errors"][-1]["message"] == "The question is empty."
    assert teacher.get("/api/questions").json()["total"] == 0


def test_same_file_twice_adds_no_copies(teacher: TestClient) -> None:
    content = make_excel(ROW)
    assert upload(teacher, "q.xlsx", content).json()["imported_count"] == 1
    assert upload(teacher, "q.xlsx", content).json()["imported_count"] == 0
    assert teacher.get("/api/questions").json()["total"] == 1


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "cp1252"])
def test_csv_encodings(teacher: TestClient, encoding: str) -> None:
    content = make_csv(ROW | {"question": "What is a café?"}).encode(encoding)
    assert upload(teacher, "q.csv", content).json()["imported_count"] == 1
    assert teacher.get("/api/questions").json()["items"][0]["text"] == "What is a café?"


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("q.txt", b"text"),
        ("q.xlsx", b"not an excel file"),
        ("q.csv", b""),
        ("q.csv", b"topic,question\nA,B"),
        ("q.csv", ",".join(COLUMNS).encode()),
        ("q.csv", b"x" * (MAX_FILE_BYTES + 1)),
        ("q.csv", make_csv(*[ROW] * 501).encode()),
    ],
)
def test_unusable_file_is_rejected(teacher: TestClient, name: str, content: bytes) -> None:
    response = upload(teacher, name, content)
    assert response.status_code == 400
    assert isinstance(response.json()["detail"], str)
