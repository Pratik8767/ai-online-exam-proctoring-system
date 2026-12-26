"""Exam-taking API, for students only."""

from fastapi import APIRouter

from app.core.database import utc_now
from app.core.dependencies import DbSession, StudentUser
from app.models import Attempt, ExamQuestion
from app.schemas.attempt import (
    AnswerInput,
    AttemptResume,
    AttemptStart,
    AttemptState,
    AttemptTime,
    PaperOption,
    PaperQuestion,
    SavedAnswer,
    SubmitRequest,
)
from app.services import attempt_service

router = APIRouter(prefix="/api/attempts", tags=["Attempts"])


def to_time(attempt: Attempt) -> AttemptTime:
    seconds = (attempt.deadline_at - utc_now()).total_seconds()
    return AttemptTime(status=attempt.status, seconds_remaining=max(seconds, 0))


def to_paper_question(entry: ExamQuestion) -> PaperQuestion:
    """Copy only what the student may see. The correct answer is left out."""
    question = entry.question
    return PaperQuestion(
        id=question.id,
        type=question.type,
        text=question.text,
        marks=entry.marks,
        negative_marks=entry.negative_marks,
        options=[PaperOption(id=option.id, text=option.text) for option in question.options],
    )


def to_state(attempt: Attempt) -> AttemptState:
    entries = {entry.question_id: entry for entry in attempt.exam.exam_questions}
    return AttemptState(
        **to_time(attempt).model_dump(),
        id=attempt.id,
        exam_title=attempt.exam.title,
        deadline_at=attempt.deadline_at,
        session_token=attempt.session_token,
        questions=[to_paper_question(entries[id_]) for id_ in attempt.question_order],
        answers=[
            SavedAnswer(
                question_id=answer.question_id,
                selected_option_ids=answer.selected_option_ids or [],
                numeric_value=answer.numeric_value,
                text_answer=answer.text_answer,
                is_marked_for_review=answer.is_marked_for_review,
            )
            for answer in attempt.answers
        ],
    )


@router.post("", status_code=201)
def start_attempt(data: AttemptStart, student: StudentUser, db: DbSession) -> AttemptState:
    attempt = attempt_service.start_attempt(db, data.exam_id, data.has_consented, student)
    return to_state(attempt)


@router.post("/resume")
def resume_attempt(data: AttemptResume, student: StudentUser, db: DbSession) -> AttemptState:
    """Open the exam page again. The deadline and the question order stay the same."""
    return to_state(attempt_service.resume_attempt(db, data.exam_id, student))


@router.get("/{attempt_id}/status")
def get_status(attempt_id: int, student: StudentUser, db: DbSession) -> AttemptTime:
    """Return the remaining time according to the server."""
    return to_time(attempt_service.get_open_or_closed_attempt(db, attempt_id, student))


@router.put("/{attempt_id}/answers/{question_id}")
def save_answer(
    attempt_id: int, question_id: int, data: AnswerInput, student: StudentUser, db: DbSession
) -> AttemptTime:
    return to_time(attempt_service.save_answer(db, attempt_id, question_id, data, student))


@router.post("/{attempt_id}/submit")
def submit_attempt(
    attempt_id: int, data: SubmitRequest, student: StudentUser, db: DbSession
) -> AttemptTime:
    attempt = attempt_service.submit_attempt(db, attempt_id, data.session_token, student)
    return to_time(attempt)
