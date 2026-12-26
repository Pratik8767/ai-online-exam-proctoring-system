"""Question bank."""

from decimal import Decimal

from sqlalchemy import ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import Difficulty, QuestionType, enum_column
from app.models.subject import Subject


class Question(Base):
    """A question of any type. Answer columns are filled only for the matching type."""

    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"), index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    topic: Mapped[str] = mapped_column(String(100))
    difficulty: Mapped[Difficulty] = mapped_column(enum_column(Difficulty))
    type: Mapped[QuestionType] = mapped_column(enum_column(QuestionType))
    text: Mapped[str] = mapped_column(Text)
    numeric_answer: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    numeric_tolerance: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    model_answer: Mapped[str | None] = mapped_column(Text)
    keywords: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(default=True)

    subject: Mapped[Subject] = relationship()
    options: Mapped[list["Option"]] = relationship(
        order_by="Option.position", cascade="all, delete-orphan"
    )


class Option(Base):
    """One choice of a choice-based question."""

    __tablename__ = "options"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), index=True)
    text: Mapped[str] = mapped_column(Text)
    is_correct: Mapped[bool] = mapped_column(default=False)
    position: Mapped[int]
