"""Request and response shapes for marks, reviews and results."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models import AttemptStatus, ExamStatus, QuestionType, ReviewDecision, ViolationType


class MarksInput(BaseModel):
    marks: Annotated[Decimal, Field(ge=0, le=1000, decimal_places=2)]


class ReviewedAnswer(BaseModel):
    """One question with the student's answer and the correct answer, for the teacher."""

    question_id: int
    type: QuestionType
    text: str
    student_answer: str | None
    correct_answer: str
    max_marks: Decimal
    suggested_marks: Decimal | None
    awarded_marks: Decimal | None


class AnswerSheet(BaseModel):
    attempt_id: int
    exam_id: int
    exam_title: str
    student_name: str
    status: AttemptStatus
    is_locked: bool
    score: Decimal
    max_score: Decimal
    pending_count: int
    answers: list[ReviewedAnswer]


class ViolationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    type: ViolationType
    points_deducted: int
    occurred_at: datetime


class ProctoringReport(BaseModel):
    """Everything the teacher needs for the final decision."""

    trust_score: int
    needs_decision: bool
    decision: ReviewDecision
    note: str | None
    is_locked: bool
    violations: list[ViolationResponse]


class DecisionInput(BaseModel):
    decision: ReviewDecision
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""


class StudentResultRow(BaseModel):
    """One line of the rank list. A student without an attempt has empty values."""

    student_name: str
    email: str
    attempt_id: int | None = None
    status: AttemptStatus | None = None
    pending_count: int = 0
    trust_score: int | None = None
    needs_decision: bool = False
    decision: ReviewDecision | None = None
    score: Decimal | None = None
    percentage: Decimal | None = None
    is_passed: bool | None = None
    rank: int | None = None


class ExamResults(BaseModel):
    exam_id: int
    exam_title: str
    status: ExamStatus
    has_ended: bool
    max_score: Decimal
    # Why the results cannot be published yet, or None when they can.
    publish_blocker: str | None
    rows: list[StudentResultRow]


class QuestionMarks(BaseModel):
    text: str
    max_marks: Decimal
    awarded_marks: Decimal


class StudentResult(BaseModel):
    """A published result, for the student."""

    attempt_id: int
    exam_title: str
    subject_name: str
    student_name: str
    submitted_at: datetime
    score: Decimal
    max_score: Decimal
    percentage: Decimal
    pass_percentage: Decimal
    is_passed: bool
    is_disqualified: bool
    rank: int | None
    ranked_count: int
    questions: list[QuestionMarks]
