"""Rules for managing the question bank."""

from dataclasses import dataclass

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AccessDeniedError, ConflictError, NotFoundError
from app.models import (
    Attempt,
    Difficulty,
    ExamQuestion,
    Option,
    Question,
    QuestionType,
    User,
)
from app.schemas.question import QuestionInput
from app.services.subject_service import get_active_subject


@dataclass
class QuestionFilter:
    """Search choices. Empty values are ignored."""

    subject_id: int | None = None
    difficulty: Difficulty | None = None
    type: QuestionType | None = None
    created_by: int | None = None
    search: str = ""


def list_questions(
    db: Session, filters: QuestionFilter, page: int, page_size: int
) -> tuple[list[Question], int]:
    """Return one page of questions, newest first, and the total number found."""
    query = apply_filters(select(Question), filters)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    page_query = (
        query.options(selectinload(Question.options))
        .order_by(Question.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(page_query)), total


def apply_filters(query: Select, filters: QuestionFilter) -> Select:
    """Add the chosen filters to a question query."""
    query = query.where(Question.is_active.is_(True))
    for field in ("subject_id", "difficulty", "type", "created_by"):
        value = getattr(filters, field)
        if value is not None:
            query = query.where(getattr(Question, field) == value)
    term = filters.search.strip()
    if term:
        query = query.where(
            or_(
                Question.text.icontains(term, autoescape=True),
                Question.topic.icontains(term, autoescape=True),
            )
        )
    return query


def create_question(db: Session, data: QuestionInput, teacher: User) -> Question:
    """Add one question to the bank."""
    get_active_subject(db, data.subject_id)
    question = build_question(data, teacher)
    db.add(question)
    db.commit()
    return question


def build_question(data: QuestionInput, teacher: User) -> Question:
    """Turn checked input into a new question without saving it."""
    question = Question(created_by=teacher.id)
    fill_question(question, data)
    return question


def fill_question(question: Question, data: QuestionInput) -> None:
    """Copy every field and option from the input."""
    for field, value in data.model_dump(exclude={"options"}).items():
        setattr(question, field, value)
    question.options = [
        Option(text=option.text, is_correct=option.is_correct, position=position)
        for position, option in enumerate(data.options)
    ]


def update_question(db: Session, question_id: int, data: QuestionInput, teacher: User) -> Question:
    """Replace a question. Limits apply once an exam uses it."""
    question = get_own_question(db, question_id, teacher)
    if has_attempts(db, question.id):
        raise ConflictError("Students have already started an exam with this question.")
    if is_used(db, question.id):
        if data.subject_id != question.subject_id or data.type != question.type:
            raise ConflictError("An exam uses this question, so its subject and type are fixed.")
    if data.subject_id != question.subject_id:
        get_active_subject(db, data.subject_id)
    fill_question(question, data)
    db.commit()
    return question


def delete_question(db: Session, question_id: int, teacher: User) -> None:
    """Delete an unused question. A used one is only hidden, so its exams still work."""
    question = get_own_question(db, question_id, teacher)
    if is_used(db, question.id):
        question.is_active = False
    else:
        db.delete(question)
    db.commit()


def get_own_question(db: Session, question_id: int, teacher: User) -> Question:
    """Return a question that this teacher may change."""
    question = db.get(Question, question_id)
    if question is None or not question.is_active:
        raise NotFoundError("Question not found.")
    if question.created_by != teacher.id:
        raise AccessDeniedError("You can change only your own questions.")
    return question


def is_used(db: Session, question_id: int) -> bool:
    """Check whether any exam contains the question."""
    query = select(ExamQuestion.id).where(ExamQuestion.question_id == question_id)
    return db.scalar(query.limit(1)) is not None


def has_attempts(db: Session, question_id: int) -> bool:
    """Check whether a student has started an exam that contains the question."""
    query = (
        select(Attempt.id)
        .join(ExamQuestion, ExamQuestion.exam_id == Attempt.exam_id)
        .where(ExamQuestion.question_id == question_id)
    )
    return db.scalar(query.limit(1)) is not None
