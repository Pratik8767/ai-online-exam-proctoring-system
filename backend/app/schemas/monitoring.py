"""Response shapes for live monitoring."""

from datetime import datetime

from pydantic import BaseModel

from app.models import AttemptStatus, ViolationType
from app.schemas.exam import ExamTiming


class ViolationAlert(BaseModel):
    """One violation, sent to the teacher as soon as it happens."""

    violation_id: int
    attempt_id: int
    student_name: str
    type: ViolationType
    points_deducted: int
    occurred_at: datetime
    trust_score: int


class MonitoredStudent(BaseModel):
    """One assigned student. Without an attempt the values are empty."""

    student_name: str
    attempt_id: int | None = None
    status: AttemptStatus | None = None
    is_online: bool = False
    answered_count: int = 0
    violation_count: int = 0
    trust_score: int | None = None


class MonitoringState(BaseModel):
    exam_title: str
    timing: ExamTiming
    question_count: int
    students: list[MonitoredStudent]
    alerts: list[ViolationAlert]
