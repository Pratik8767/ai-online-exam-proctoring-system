"""Imports questions from a file. One wrong row stops the whole import."""

from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import describe_validation_errors
from app.models import Question, QuestionType, User
from app.schemas.question import ImportReport, ImportRowError, QuestionInput
from app.services.question_file_service import OPTION_COLUMNS, OPTION_LETTERS, read_rows
from app.services.question_service import build_question
from app.services.subject_service import list_subjects


def import_questions(db: Session, filename: str, content: bytes, teacher: User) -> ImportReport:
    """Save every question, or save nothing and report each wrong row."""
    subject_ids = {subject.code: subject.id for subject in list_subjects(db, False)}
    known_questions = get_known_questions(db, teacher)
    questions: list[QuestionInput] = []
    errors: list[ImportRowError] = []

    for number, row in read_rows(filename, content):
        try:
            question = parse_row(row, subject_ids)
            key = (question.subject_id, question.text.lower())
            if key in known_questions:
                raise ValueError("You already have this question, or it is repeated in the file.")
            known_questions.add(key)
            questions.append(question)
        except ValidationError as error:
            message = describe_validation_errors(error.errors())
            errors.append(ImportRowError(row=number, message=message))
        except ValueError as error:
            errors.append(ImportRowError(row=number, message=str(error)))

    if errors:
        return ImportReport(imported_count=0, errors=errors)
    db.add_all(build_question(question, teacher) for question in questions)
    db.commit()
    return ImportReport(imported_count=len(questions), errors=[])


def get_known_questions(db: Session, teacher: User) -> set[tuple[int, str]]:
    """Return the teacher's questions, so uploading a file twice adds no copies."""
    query = select(Question.subject_id, Question.text).where(
        Question.created_by == teacher.id, Question.is_active.is_(True)
    )
    return {(subject_id, text.lower()) for subject_id, text in db.execute(query)}


def parse_row(row: dict[str, str], subject_ids: dict[str, int]) -> QuestionInput:
    """Turn one file row into a checked question."""
    subject_id = subject_ids.get(row["subject_code"].upper())
    if subject_id is None:
        raise ValueError(f"Unknown subject code '{row['subject_code']}'.")
    if not row["question"]:
        raise ValueError("The question is empty.")
    question_type = row["type"].lower()
    data: dict[str, Any] = {
        "subject_id": subject_id,
        "topic": row["topic"],
        "difficulty": row["difficulty"].lower(),
        "type": question_type,
        "text": row["question"],
        "model_answer": row["model_answer"],
        "keywords": row["keywords"],
    }
    if question_type == QuestionType.NUMERICAL:
        data["numeric_answer"] = row["correct_answer"] or None
        data["numeric_tolerance"] = row["tolerance"] or None
    elif question_type == QuestionType.TRUE_FALSE:
        data["options"] = parse_true_false(row["correct_answer"])
    elif question_type in (QuestionType.SINGLE_CHOICE, QuestionType.MULTIPLE_CHOICE):
        data["options"] = parse_options(row)
    return QuestionInput.model_validate(data)


def parse_true_false(answer: str) -> list[dict[str, Any]]:
    """Build the two fixed options."""
    if answer.lower() not in ("true", "false"):
        raise ValueError("Correct answer must be True or False.")
    return [
        {"text": text, "is_correct": text.lower() == answer.lower()} for text in ("True", "False")
    ]


def parse_options(row: dict[str, str]) -> list[dict[str, Any]]:
    """Build options from the filled columns. Correct letters look like "B" or "A,C"."""
    correct_letters = {
        letter.strip().upper()
        for letter in row["correct_answer"].replace(";", ",").split(",")
        if letter.strip()
    }
    options = {
        letter: row[column] for letter, column in zip(OPTION_LETTERS, OPTION_COLUMNS) if row[column]
    }
    wrong_letters = sorted(correct_letters - options.keys())
    if wrong_letters:
        raise ValueError(f"Correct answer has no matching option: {', '.join(wrong_letters)}.")
    return [
        {"text": text, "is_correct": letter in correct_letters} for letter, text in options.items()
    ]
