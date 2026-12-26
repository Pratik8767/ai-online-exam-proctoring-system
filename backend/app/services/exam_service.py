"""Rules for creating, assigning and publishing exams."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import utc_now
from app.core.errors import ConflictError, InvalidRequestError, NotFoundError
from app.models import (
    Attempt,
    Exam,
    ExamAssignment,
    ExamQuestion,
    ExamStatus,
    Question,
    QuestionType,
    User,
)
from app.schemas.exam import ExamInput, ExamQuestionInput, ExamTiming
from app.services.subject_service import get_active_subject
from app.services.user_service import list_active_students


def get_timing(exam: Exam) -> ExamTiming:
    """Compare the exam window with the current time."""
    now = utc_now()
    if now < exam.starts_at:
        return ExamTiming.UPCOMING
    return ExamTiming.LIVE if now < exam.ends_at else ExamTiming.ENDED


def list_exams(db: Session, teacher: User) -> list[Exam]:
    """Return the teacher's exams, latest first."""
    query = (
        select(Exam)
        .where(Exam.created_by == teacher.id)
        .options(selectinload(Exam.exam_questions), selectinload(Exam.assignments))
        .order_by(Exam.starts_at.desc(), Exam.id.desc())
    )
    return list(db.scalars(query))


def list_assigned_exams(db: Session, student: User) -> list[Exam]:
    """Return the published exams assigned to the student."""
    query = (
        select(Exam)
        .join(ExamAssignment)
        .where(ExamAssignment.student_id == student.id, Exam.status != ExamStatus.DRAFT)
        .options(selectinload(Exam.exam_questions))
        .order_by(Exam.starts_at.desc(), Exam.id.desc())
    )
    return list(db.scalars(query))


def get_own_exam(db: Session, exam_id: int, teacher: User) -> Exam:
    """Return the teacher's exam. Another teacher's exam looks like a missing one."""
    exam = db.get(Exam, exam_id)
    if exam is None or exam.created_by != teacher.id:
        raise NotFoundError("Exam not found.")
    return exam


def get_draft_exam(db: Session, exam_id: int, teacher: User) -> Exam:
    """Return the teacher's exam if it can still be edited."""
    exam = get_own_exam(db, exam_id, teacher)
    if exam.status != ExamStatus.DRAFT:
        raise ConflictError("Move the exam back to draft before changing it.")
    return exam


def create_exam(db: Session, data: ExamInput, teacher: User) -> Exam:
    """Create an exam as a draft."""
    get_active_subject(db, data.subject_id)
    exam = Exam(**data.model_dump(), created_by=teacher.id)
    db.add(exam)
    db.commit()
    return exam


def update_exam(db: Session, exam_id: int, data: ExamInput, teacher: User) -> Exam:
    """Change the settings of a draft."""
    exam = get_draft_exam(db, exam_id, teacher)
    if data.subject_id != exam.subject_id:
        if exam.exam_questions:
            raise ConflictError("Remove the questions before changing the subject.")
        get_active_subject(db, data.subject_id)
    for field, value in data.model_dump().items():
        setattr(exam, field, value)
    db.commit()
    return exam


def delete_exam(db: Session, exam_id: int, teacher: User) -> None:
    """Delete a draft with its question list and assignments."""
    db.delete(get_draft_exam(db, exam_id, teacher))
    db.commit()


def set_questions(
    db: Session, exam_id: int, items: list[ExamQuestionInput], teacher: User
) -> Exam:
    """Replace the question list of a draft."""
    exam = get_draft_exam(db, exam_id, teacher)
    question_ids = [item.question_id for item in items]
    if len(set(question_ids)) != len(question_ids):
        raise InvalidRequestError("The same question was added twice.")

    questions = {
        question.id: question
        for question in db.scalars(select(Question).where(Question.id.in_(question_ids)))
    }
    existing = {entry.question_id: entry for entry in exam.exam_questions}
    entries = []
    for item in items:
        question = questions.get(item.question_id)
        check_question_fits(exam, question, item, is_new=item.question_id not in existing)
        entry = existing.get(item.question_id) or ExamQuestion(question_id=item.question_id)
        entry.marks = item.marks
        entry.negative_marks = item.negative_marks
        entries.append(entry)
    exam.exam_questions = entries
    db.commit()
    return exam


def check_question_fits(
    exam: Exam, question: Question | None, item: ExamQuestionInput, is_new: bool
) -> None:
    """Stop if the question cannot be placed in this exam."""
    if question is None or (is_new and not question.is_active):
        raise NotFoundError("A selected question no longer exists.")
    if question.subject_id != exam.subject_id:
        raise InvalidRequestError("Every question must belong to the exam's subject.")
    if question.type == QuestionType.DESCRIPTIVE and item.negative_marks > 0:
        raise InvalidRequestError("Descriptive questions cannot have negative marks.")


def set_students(db: Session, exam_id: int, student_ids: list[int], teacher: User) -> Exam:
    """Replace the student list. A late student can be added until the exam closes."""
    exam = get_own_exam(db, exam_id, teacher)
    new_ids = set(student_ids)
    existing = {assignment.student_id: assignment for assignment in exam.assignments}

    if exam.status != ExamStatus.DRAFT:
        if get_timing(exam) == ExamTiming.ENDED:
            raise ConflictError("The exam has ended, so its students cannot be changed.")
        if not new_ids:
            raise InvalidRequestError("A published exam needs at least one student.")
        started_ids = set(
            db.scalars(select(Attempt.student_id).where(Attempt.exam_id == exam.id))
        )
        if started_ids - new_ids:
            raise ConflictError("A student who has started the exam cannot be removed.")

    active_ids = {student.id for student in list_active_students(db)}
    if new_ids - existing.keys() - active_ids:
        raise NotFoundError("A selected student no longer exists or is inactive.")
    exam.assignments = [
        existing.get(student_id) or ExamAssignment(student_id=student_id)
        for student_id in sorted(new_ids)
    ]
    db.commit()
    return exam


def publish_exam(db: Session, exam_id: int, teacher: User) -> Exam:
    """Make a complete draft visible to its students."""
    exam = get_draft_exam(db, exam_id, teacher)
    if not exam.exam_questions:
        raise InvalidRequestError("Add at least one question before publishing.")
    if not exam.assignments:
        raise InvalidRequestError("Assign at least one student before publishing.")
    if get_timing(exam) == ExamTiming.ENDED:
        raise InvalidRequestError("The closing time has already passed.")
    exam.status = ExamStatus.PUBLISHED
    db.commit()
    return exam


def unpublish_exam(db: Session, exam_id: int, teacher: User) -> Exam:
    """Move an exam back to draft while no student has started it."""
    exam = get_own_exam(db, exam_id, teacher)
    if exam.status != ExamStatus.PUBLISHED:
        raise ConflictError("Only a published exam can be moved back to draft.")
    if db.scalar(select(Attempt.id).where(Attempt.exam_id == exam.id).limit(1)) is not None:
        raise ConflictError("A student has already started this exam.")
    exam.status = ExamStatus.DRAFT
    db.commit()
    return exam
