"""All database tables. Importing this package registers every model."""

from app.models.attempt import Answer, Attempt, Violation
from app.models.enums import (
    AttemptStatus,
    Difficulty,
    ExamStatus,
    QuestionType,
    ReviewDecision,
    UserRole,
    ViolationType,
)
from app.models.exam import Exam, ExamAssignment, ExamQuestion
from app.models.question import Option, Question
from app.models.result import Certificate, Result
from app.models.subject import Subject
from app.models.user import User

__all__ = [
    "Answer",
    "Attempt",
    "AttemptStatus",
    "Certificate",
    "Difficulty",
    "Exam",
    "ExamAssignment",
    "ExamQuestion",
    "ExamStatus",
    "Option",
    "Question",
    "QuestionType",
    "Result",
    "ReviewDecision",
    "Subject",
    "User",
    "UserRole",
    "Violation",
    "ViolationType",
]
