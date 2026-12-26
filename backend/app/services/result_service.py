"""Rank list, publishing and the student's own result."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.core.errors import ConflictError, NotFoundError
from app.models import Attempt, AttemptStatus, Exam, ExamStatus, Result, ReviewDecision, User
from app.schemas.exam import ExamTiming
from app.schemas.result import ExamResults, QuestionMarks, StudentResult, StudentResultRow
from app.services.attempt_service import get_own_attempt
from app.services.exam_service import get_own_exam, get_timing
from app.services.grading_service import ZERO, count_pending
from app.services.violation_service import needs_decision


def list_attempts(db: Session, exam: Exam) -> list[Attempt]:
    """Return all attempts at the exam."""
    return list(db.scalars(select(Attempt).where(Attempt.exam_id == exam.id)))


def get_exam_results(db: Session, exam_id: int, teacher: User) -> ExamResults:
    """Return one line per assigned student, best score first."""
    exam = get_own_exam(db, exam_id, teacher)
    attempts = list_attempts(db, exam)
    attempts_by_student = {attempt.student_id: attempt for attempt in attempts}
    rows = [
        to_result_row(assignment.student, attempts_by_student.get(assignment.student_id))
        for assignment in exam.assignments
    ]
    rows.sort(key=lambda row: (row.score is None, -(row.score or ZERO), row.student_name.lower()))
    return ExamResults(
        exam_id=exam.id,
        exam_title=exam.title,
        status=exam.status,
        has_ended=get_timing(exam) == ExamTiming.ENDED,
        max_score=sum((entry.marks for entry in exam.exam_questions), ZERO),
        publish_blocker=find_publish_blocker(exam, attempts),
        rows=rows,
    )


def to_result_row(student: User, attempt: Attempt | None) -> StudentResultRow:
    row = StudentResultRow(student_name=student.full_name, email=student.email)
    if attempt is None:
        return row
    row.attempt_id = attempt.id
    row.status = attempt.status
    row.trust_score = attempt.trust_score
    row.needs_decision = needs_decision(attempt)
    row.decision = attempt.review_decision
    if attempt.result is not None:
        row.pending_count = count_pending(attempt)
        row.score = attempt.result.score
        row.percentage = attempt.result.percentage
        row.is_passed = attempt.result.is_passed
        row.rank = attempt.result.rank
    return row


def find_publish_blocker(exam: Exam, attempts: list[Attempt]) -> str | None:
    """Explain why results cannot be published, or return None if they can."""
    if exam.status == ExamStatus.DRAFT:
        return "The exam is still a draft."
    if exam.status == ExamStatus.RESULTS_PUBLISHED:
        return "The results are already published."
    if any(attempt.status == AttemptStatus.IN_PROGRESS for attempt in attempts):
        return "A student is still taking the exam."
    if get_timing(exam) != ExamTiming.ENDED and len(attempts) < len(exam.assignments):
        return "The exam is still open and some students have not taken it."
    pending_count = sum(count_pending(attempt) for attempt in attempts)
    if pending_count:
        return f"{pending_count} descriptive answer(s) still need marks."
    undecided_count = sum(needs_decision(attempt) for attempt in attempts)
    if undecided_count:
        return f"{undecided_count} attempt(s) with a low trust score need your decision."
    return None


def publish_results(db: Session, exam_id: int, teacher: User) -> ExamResults:
    """Calculate ranks, lock the marks and show the results to students."""
    exam = get_own_exam(db, exam_id, teacher)
    attempts = list_attempts(db, exam)
    blocker = find_publish_blocker(exam, attempts)
    if blocker:
        raise ConflictError(blocker)
    ranked = [attempt for attempt in attempts if not is_disqualified(attempt)]
    set_ranks([attempt.result for attempt in ranked])
    for attempt in attempts:
        if is_disqualified(attempt):
            attempt.result.is_passed = False
    exam.status = ExamStatus.RESULTS_PUBLISHED
    exam.results_published_at = utc_now()
    db.commit()
    return get_exam_results(db, exam_id, teacher)


def is_disqualified(attempt: Attempt) -> bool:
    return attempt.review_decision == ReviewDecision.DISQUALIFIED


def set_ranks(results: list[Result]) -> None:
    """Give equal scores the same rank, for example 1, 1, 3."""
    scores = [result.score for result in results]
    for result in results:
        result.rank = 1 + sum(score > result.score for score in scores)


def get_student_result(db: Session, attempt_id: int, student: User) -> StudentResult:
    """Return the student's own result after it is published."""
    attempt = get_own_attempt(db, attempt_id, student)
    exam, result = attempt.exam, attempt.result
    if exam.status != ExamStatus.RESULTS_PUBLISHED or result is None:
        raise NotFoundError("This result is not published yet.")
    marks = {answer.question_id: answer.awarded_marks for answer in attempt.answers}
    entries = {entry.question_id: entry for entry in exam.exam_questions}
    ranked_count = db.scalar(
        select(func.count())
        .select_from(Result)
        .join(Attempt)
        .where(Attempt.exam_id == exam.id, Result.rank.is_not(None))
    )
    return StudentResult(
        attempt_id=attempt.id,
        exam_title=exam.title,
        subject_name=exam.subject.name,
        student_name=attempt.student.full_name,
        submitted_at=attempt.submitted_at,
        score=result.score,
        max_score=result.max_score,
        percentage=result.percentage,
        pass_percentage=exam.pass_percentage,
        is_passed=result.is_passed,
        is_disqualified=is_disqualified(attempt),
        rank=result.rank,
        ranked_count=ranked_count or 0,
        questions=[
            QuestionMarks(
                text=entries[question_id].question.text,
                max_marks=entries[question_id].marks,
                awarded_marks=marks.get(question_id, ZERO),
            )
            for question_id in attempt.question_order
        ],
    )
