"""Exam-taking API, for students only."""

from fastapi import APIRouter, BackgroundTasks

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
    SessionRequest,
    ViolationInput,
    ViolationReply,
)
from app.services import attempt_service, violation_service
from app.websocket.connections import connections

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
        proctoring_enabled=attempt.exam.proctoring_enabled,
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


@router.post("/{attempt_id}/heartbeat")
def send_heartbeat(
    attempt_id: int, data: SessionRequest, student: StudentUser, db: DbSession
) -> AttemptTime:
    """Tell the server that the exam page is open, and get the remaining time."""
    attempt = attempt_service.record_heartbeat(db, attempt_id, data.session_token, student)
    return to_time(attempt)


@router.post("/{attempt_id}/violations")
def report_violation(
    attempt_id: int,
    data: ViolationInput,
    student: StudentUser,
    db: DbSession,
    background_tasks: BackgroundTasks,
) -> ViolationReply:
    """Save a violation and show it on the teacher's screen at once."""
    attempt = attempt_service.get_own_attempt(db, attempt_id, student)
    violation = violation_service.record_violation(db, attempt, data.type, data.session_token)
    if violation is not None:
        alert = violation_service.create_alert(violation, attempt)
        background_tasks.add_task(
            connections.broadcast, attempt.exam_id, alert.model_dump(mode="json")
        )
    return ViolationReply(is_counted=violation is not None)


@router.put("/{attempt_id}/answers/{question_id}")
def save_answer(
    attempt_id: int, question_id: int, data: AnswerInput, student: StudentUser, db: DbSession
) -> AttemptTime:
    return to_time(attempt_service.save_answer(db, attempt_id, question_id, data, student))


@router.post("/{attempt_id}/submit")
def submit_attempt(
    attempt_id: int, data: SessionRequest, student: StudentUser, db: DbSession
) -> AttemptTime:
    attempt = attempt_service.submit_attempt(db, attempt_id, data.session_token, student)
    return to_time(attempt)
