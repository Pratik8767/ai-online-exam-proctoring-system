"""Exams, their questions and their assigned students."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UtcDateTime, utc_now
from app.models.enums import ExamStatus, enum_column
from app.models.question import Question
from app.models.subject import Subject
from app.models.user import User


class Exam(Base):
    """An exam that students can take within a time window."""

    __tablename__ = "exams"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"), index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    instructions: Mapped[str | None] = mapped_column(Text)
    starts_at: Mapped[datetime] = mapped_column(UtcDateTime)
    ends_at: Mapped[datetime] = mapped_column(UtcDateTime)
    duration_minutes: Mapped[int]
    pass_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    proctoring_enabled: Mapped[bool] = mapped_column(default=True)
    status: Mapped[ExamStatus] = mapped_column(enum_column(ExamStatus), default=ExamStatus.DRAFT)
    results_published_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    subject: Mapped[Subject] = relationship()
    exam_questions: Mapped[list["ExamQuestion"]] = relationship(
        order_by="ExamQuestion.id", cascade="all, delete-orphan"
    )
    assignments: Mapped[list["ExamAssignment"]] = relationship(cascade="all, delete-orphan")


class ExamQuestion(Base):
    """A question placed in an exam, with its marks."""

    __tablename__ = "exam_questions"
    __table_args__ = (UniqueConstraint("exam_id", "question_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"))
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), index=True)
    marks: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    negative_marks: Mapped[Decimal] = mapped_column(Numeric(8, 2), default=Decimal("0"))

    question: Mapped[Question] = relationship()


class ExamAssignment(Base):
    """Permission for one student to take an exam."""

    __tablename__ = "exam_assignments"
    __table_args__ = (UniqueConstraint("exam_id", "student_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"))
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    assigned_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)

    student: Mapped[User] = relationship()
