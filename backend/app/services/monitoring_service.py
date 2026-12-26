"""The current state of a running exam, for the teacher."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import utc_now
from app.models import Attempt, AttemptStatus, User, Violation
from app.schemas.monitoring import MonitoredStudent, MonitoringState
from app.services.exam_service import get_own_exam, get_timing
from app.services.grading_service import is_answered
from app.services.violation_service import create_alert

# The exam page sends a heartbeat every 10 seconds.
ONLINE_LIMIT = timedelta(seconds=25)
MAX_ALERTS = 50


def get_monitoring_state(db: Session, exam_id: int, teacher: User) -> MonitoringState:
    """Return every assigned student and the latest alerts."""
    exam = get_own_exam(db, exam_id, teacher)
    query = (
        select(Attempt)
        .where(Attempt.exam_id == exam.id)
        .options(selectinload(Attempt.answers), selectinload(Attempt.violations))
    )
    attempts = {attempt.student_id: attempt for attempt in db.scalars(query)}
    latest_violations = db.scalars(
        select(Violation)
        .join(Attempt)
        .where(Attempt.exam_id == exam.id)
        .order_by(Violation.id.desc())
        .limit(MAX_ALERTS)
    )
    attempts_by_id = {attempt.id: attempt for attempt in attempts.values()}
    students = [
        to_monitored_student(assignment.student, attempts.get(assignment.student_id))
        for assignment in exam.assignments
    ]
    students.sort(key=lambda student: student.student_name.lower())
    return MonitoringState(
        exam_title=exam.title,
        timing=get_timing(exam),
        question_count=len(exam.exam_questions),
        students=students,
        alerts=[
            create_alert(violation, attempts_by_id[violation.attempt_id])
            for violation in latest_violations
        ],
    )


def to_monitored_student(student: User, attempt: Attempt | None) -> MonitoredStudent:
    if attempt is None:
        return MonitoredStudent(student_name=student.full_name)
    was_seen_recently = utc_now() - attempt.last_seen_at < ONLINE_LIMIT
    return MonitoredStudent(
        student_name=student.full_name,
        attempt_id=attempt.id,
        status=attempt.status,
        is_online=attempt.status == AttemptStatus.IN_PROGRESS and was_seen_recently,
        answered_count=sum(is_answered(answer) for answer in attempt.answers),
        violation_count=len(attempt.violations),
        trust_score=attempt.trust_score,
    )
