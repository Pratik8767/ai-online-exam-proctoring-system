"""Rules for violations and the trust score. See planning/03_DATABASE.md."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.core.errors import InvalidRequestError
from app.models import Attempt, AttemptStatus, ReviewDecision, Violation, ViolationType
from app.schemas.monitoring import ViolationAlert
from app.services.attempt_service import lock_open_attempt

DEDUCTIONS = {
    ViolationType.TAB_SWITCH: 10,
    ViolationType.FULLSCREEN_EXIT: 10,
    ViolationType.MULTIPLE_FACES: 15,
    ViolationType.FACE_MISSING: 5,
    ViolationType.COPY_PASTE: 5,
}
CAMERA_VIOLATIONS = {ViolationType.MULTIPLE_FACES, ViolationType.FACE_MISSING}
COOLDOWN = timedelta(seconds=10)
# Below this score the teacher must decide before the results are published.
DECISION_THRESHOLD = 60


def record_violation(
    db: Session, attempt: Attempt, violation_type: ViolationType, session_token: str
) -> Violation | None:
    """Save a violation and lower the trust score. Return None during the cooldown."""
    if violation_type in CAMERA_VIOLATIONS and not attempt.exam.proctoring_enabled:
        raise InvalidRequestError("This exam does not use the webcam.")
    # The lock also makes parallel reports wait, so none can skip the cooldown.
    lock_open_attempt(db, attempt, session_token)
    db.refresh(attempt)
    now = utc_now()
    if is_in_cooldown(db, attempt, violation_type):
        db.commit()
        return None
    violation = Violation(
        attempt_id=attempt.id,
        type=violation_type,
        points_deducted=DEDUCTIONS[violation_type],
        occurred_at=now,
    )
    db.add(violation)
    attempt.trust_score = max(attempt.trust_score - violation.points_deducted, 0)
    db.commit()
    return violation


def is_in_cooldown(db: Session, attempt: Attempt, violation_type: ViolationType) -> bool:
    """Check whether the same type was already counted a moment ago."""
    query = select(Violation.id).where(
        Violation.attempt_id == attempt.id,
        Violation.type == violation_type,
        Violation.occurred_at > utc_now() - COOLDOWN,
    )
    return db.scalar(query.limit(1)) is not None


def create_alert(violation: Violation, attempt: Attempt) -> ViolationAlert:
    """Prepare a violation for the teacher's monitoring page."""
    return ViolationAlert(
        violation_id=violation.id,
        attempt_id=attempt.id,
        student_name=attempt.student.full_name,
        type=violation.type,
        points_deducted=violation.points_deducted,
        occurred_at=violation.occurred_at,
        trust_score=attempt.trust_score,
    )


def needs_decision(attempt: Attempt) -> bool:
    """Check whether a finished attempt still waits for the teacher's decision."""
    return (
        attempt.status != AttemptStatus.IN_PROGRESS
        and attempt.trust_score < DECISION_THRESHOLD
        and attempt.review_decision == ReviewDecision.PENDING
    )
