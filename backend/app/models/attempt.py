"""Exam attempts, saved answers and proctoring violations."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import JSON, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UtcDateTime, utc_now
from app.models.enums import AttemptStatus, ReviewDecision, ViolationType, enum_column
from app.models.exam import Exam
from app.models.result import Result
from app.models.user import User

MAX_TRUST_SCORE = 100


class Attempt(Base):
    """One student's single attempt at an exam."""

    __tablename__ = "attempts"
    __table_args__ = (UniqueConstraint("exam_id", "student_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    consent_at: Mapped[datetime] = mapped_column(UtcDateTime)
    started_at: Mapped[datetime] = mapped_column(UtcDateTime)
    deadline_at: Mapped[datetime] = mapped_column(UtcDateTime)
    submitted_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    status: Mapped[AttemptStatus] = mapped_column(
        enum_column(AttemptStatus), default=AttemptStatus.IN_PROGRESS
    )
    question_order: Mapped[list[int]] = mapped_column(JSON)
    # Changes on every start or resume, so an older open tab stops working.
    session_token: Mapped[str] = mapped_column(String(64))
    last_seen_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    trust_score: Mapped[int] = mapped_column(default=MAX_TRUST_SCORE)
    review_decision: Mapped[ReviewDecision] = mapped_column(
        enum_column(ReviewDecision), default=ReviewDecision.PENDING
    )
    review_note: Mapped[str | None] = mapped_column(Text)

    exam: Mapped[Exam] = relationship()
    student: Mapped[User] = relationship()
    result: Mapped[Result | None] = relationship(cascade="all, delete-orphan")
    answers: Mapped[list["Answer"]] = relationship(cascade="all, delete-orphan")
    violations: Mapped[list["Violation"]] = relationship(
        order_by="Violation.id", cascade="all, delete-orphan"
    )


class Answer(Base):
    """The latest saved answer to one question."""

    __tablename__ = "answers"
    __table_args__ = (UniqueConstraint("attempt_id", "question_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("attempts.id"))
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), index=True)
    selected_option_ids: Mapped[list[int] | None] = mapped_column(JSON)
    numeric_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    text_answer: Mapped[str | None] = mapped_column(Text)
    is_marked_for_review: Mapped[bool] = mapped_column(default=False)
    saved_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
    suggested_marks: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    awarded_marks: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))


class Violation(Base):
    """A proctoring alert. Only the type and time are stored, never images."""

    __tablename__ = "violations"

    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("attempts.id"), index=True)
    type: Mapped[ViolationType] = mapped_column(enum_column(ViolationType))
    points_deducted: Mapped[int]
    occurred_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
