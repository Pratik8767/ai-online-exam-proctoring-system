"""Rules for taking an exam: start, resume, save, submit and time limit."""

import random
import secrets
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.core.errors import (
    AttemptClosedError,
    ConflictError,
    InvalidRequestError,
    NotFoundError,
    SessionReplacedError,
)
from app.models import (
    Answer,
    Attempt,
    AttemptStatus,
    Exam,
    ExamAssignment,
    ExamStatus,
    Question,
    QuestionType,
    User,
)
from app.schemas.attempt import AnswerInput
from app.schemas.exam import ExamTiming
from app.services.exam_service import get_timing
from app.services.grading_service import grade_attempt


def start_attempt(db: Session, exam_id: int, has_consented: bool, student: User) -> Attempt:
    """Create the student's only attempt, with a fixed question order and deadline."""
    exam = get_assigned_exam(db, exam_id, student)
    if find_attempt(db, exam_id, student) is not None:
        raise ConflictError("You have already started this exam.")
    if not has_consented:
        raise InvalidRequestError("You must accept the exam rules before starting.")
    timing = get_timing(exam)
    if timing == ExamTiming.UPCOMING:
        raise ConflictError("This exam has not opened yet.")
    if timing == ExamTiming.ENDED or exam.status != ExamStatus.PUBLISHED:
        raise ConflictError("This exam is closed.")

    now = utc_now()
    question_order = [entry.question_id for entry in exam.exam_questions]
    random.shuffle(question_order)
    attempt = Attempt(
        exam_id=exam.id,
        student_id=student.id,
        consent_at=now,
        started_at=now,
        deadline_at=min(now + timedelta(minutes=exam.duration_minutes), exam.ends_at),
        last_seen_at=now,
        question_order=question_order,
        session_token=secrets.token_urlsafe(32),
    )
    db.add(attempt)
    db.commit()
    return attempt


def resume_attempt(db: Session, exam_id: int, student: User) -> Attempt:
    """Continue an open attempt. The new token locks any older tab."""
    attempt = find_attempt(db, exam_id, student)
    if attempt is None:
        raise NotFoundError("You have not started this exam.")
    close_if_expired(db, attempt)
    if attempt.status != AttemptStatus.IN_PROGRESS:
        raise AttemptClosedError("This exam is already submitted.")
    attempt.session_token = secrets.token_urlsafe(32)
    attempt.last_seen_at = utc_now()
    db.commit()
    return attempt


def get_assigned_exam(db: Session, exam_id: int, student: User) -> Exam:
    """Return a published exam that is assigned to the student."""
    query = (
        select(Exam)
        .join(ExamAssignment)
        .where(
            Exam.id == exam_id,
            Exam.status != ExamStatus.DRAFT,
            ExamAssignment.student_id == student.id,
        )
    )
    exam = db.scalar(query)
    if exam is None:
        raise NotFoundError("Exam not found.")
    return exam


def find_attempt(db: Session, exam_id: int, student: User) -> Attempt | None:
    """Return the student's attempt at the exam, if any."""
    return db.scalar(
        select(Attempt).where(Attempt.exam_id == exam_id, Attempt.student_id == student.id)
    )


def get_attempts_by_exam(db: Session, student: User) -> dict[int, Attempt]:
    """Return all attempts of the student, by exam id."""
    query = select(Attempt).where(Attempt.student_id == student.id)
    return {attempt.exam_id: attempt for attempt in db.scalars(query)}


def get_own_attempt(db: Session, attempt_id: int, student: User) -> Attempt:
    """Return the student's attempt. Another student's attempt looks like a missing one."""
    attempt = db.get(Attempt, attempt_id)
    if attempt is None or attempt.student_id != student.id:
        raise NotFoundError("Attempt not found.")
    return attempt


def record_heartbeat(db: Session, attempt_id: int, session_token: str, student: User) -> Attempt:
    """Remember that the student is online."""
    attempt = get_own_attempt(db, attempt_id, student)
    lock_open_attempt(db, attempt, session_token)
    db.commit()
    return attempt


def save_answer(
    db: Session, attempt_id: int, question_id: int, data: AnswerInput, student: User
) -> Attempt:
    """Save the latest answer to one question."""
    attempt = get_own_attempt(db, attempt_id, student)
    if question_id not in attempt.question_order:
        raise NotFoundError("This question is not part of the exam.")
    question = db.get(Question, question_id)
    check_selected_options(question, data)

    lock_open_attempt(db, attempt, data.session_token)
    answer = db.scalar(
        select(Answer).where(Answer.attempt_id == attempt.id, Answer.question_id == question_id)
    )
    if answer is None:
        answer = Answer(attempt_id=attempt.id, question_id=question_id)
        db.add(answer)
    is_numerical = question.type == QuestionType.NUMERICAL
    is_descriptive = question.type == QuestionType.DESCRIPTIVE
    answer.selected_option_ids = sorted(set(data.selected_option_ids)) or None
    answer.numeric_value = data.numeric_value if is_numerical else None
    answer.text_answer = (data.text_answer or None) if is_descriptive else None
    answer.is_marked_for_review = data.is_marked_for_review
    answer.saved_at = utc_now()
    db.commit()
    return attempt


def check_selected_options(question: Question, data: AnswerInput) -> None:
    """Stop if the selected options do not fit the question."""
    selected_ids = set(data.selected_option_ids)
    if selected_ids - {option.id for option in question.options}:
        raise InvalidRequestError("A selected option does not belong to this question.")
    if question.type != QuestionType.MULTIPLE_CHOICE and len(selected_ids) > 1:
        raise InvalidRequestError("Select only one option.")


def lock_open_attempt(db: Session, attempt: Attempt, session_token: str) -> None:
    """Allow a change only while the attempt is open, and note that the student is online.

    The check and the write are one database statement, so nothing can be saved
    after the attempt has been graded.
    """
    now = utc_now()
    result = db.execute(
        update(Attempt)
        .where(
            Attempt.id == attempt.id,
            Attempt.status == AttemptStatus.IN_PROGRESS,
            Attempt.deadline_at > now,
            Attempt.session_token == session_token,
        )
        .values(last_seen_at=now)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 1:
        return
    db.rollback()
    db.refresh(attempt)
    close_if_expired(db, attempt)
    if attempt.status != AttemptStatus.IN_PROGRESS:
        raise AttemptClosedError("The exam is over.")
    raise SessionReplacedError("This exam was opened in another tab or browser.")


def submit_attempt(db: Session, attempt_id: int, session_token: str, student: User) -> Attempt:
    """Submit the exam. Submitting again changes nothing."""
    attempt = get_own_attempt(db, attempt_id, student)
    close_if_expired(db, attempt)
    if attempt.status == AttemptStatus.IN_PROGRESS:
        if attempt.session_token != session_token:
            raise SessionReplacedError("This exam was opened in another tab or browser.")
        close_attempt(db, attempt, AttemptStatus.SUBMITTED)
    return attempt


def close_if_expired(db: Session, attempt: Attempt) -> None:
    """Submit the attempt automatically if its time is over."""
    if attempt.status == AttemptStatus.IN_PROGRESS and utc_now() >= attempt.deadline_at:
        close_attempt(db, attempt, AttemptStatus.AUTO_SUBMITTED)


def close_attempt(db: Session, attempt: Attempt, status: AttemptStatus) -> None:
    """Close and grade an attempt. If two requests do this together, only one succeeds."""
    is_automatic = status == AttemptStatus.AUTO_SUBMITTED
    submitted_at = attempt.deadline_at if is_automatic else utc_now()
    result = db.execute(
        update(Attempt)
        .where(Attempt.id == attempt.id, Attempt.status == AttemptStatus.IN_PROGRESS)
        .values(status=status, submitted_at=submitted_at)
        .execution_options(synchronize_session=False)
    )
    db.refresh(attempt)
    if result.rowcount == 1:
        grade_attempt(attempt)
    db.commit()


def submit_expired_attempts(db: Session) -> int:
    """Submit all attempts whose time is over and return how many there were."""
    query = select(Attempt).where(
        Attempt.status == AttemptStatus.IN_PROGRESS, Attempt.deadline_at <= utc_now()
    )
    attempts = list(db.scalars(query))
    for attempt in attempts:
        close_attempt(db, attempt, AttemptStatus.AUTO_SUBMITTED)
    return len(attempts)
