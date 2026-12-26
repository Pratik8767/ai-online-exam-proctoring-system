"""The teacher's view of an answer sheet, and marks for descriptive answers."""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InvalidRequestError, NotFoundError
from app.models import (
    Answer,
    Attempt,
    AttemptStatus,
    ExamQuestion,
    ExamStatus,
    Question,
    QuestionType,
    ReviewDecision,
    User,
)
from app.schemas.result import (
    AnswerSheet,
    DecisionInput,
    ProctoringReport,
    ReviewedAnswer,
    ViolationResponse,
)
from app.services.grading_service import ZERO, count_pending, is_answered, update_result
from app.services.violation_service import needs_decision


def get_attempt_for_review(db: Session, attempt_id: int, teacher: User) -> Attempt:
    """Return a submitted attempt at one of the teacher's exams."""
    attempt = db.get(Attempt, attempt_id)
    if attempt is None or attempt.exam.created_by != teacher.id:
        raise NotFoundError("Attempt not found.")
    if attempt.status == AttemptStatus.IN_PROGRESS:
        raise ConflictError("The student is still taking this exam.")
    return attempt


def get_answer_sheet(db: Session, attempt_id: int, teacher: User) -> AnswerSheet:
    """Return every question with the given and the correct answer."""
    attempt = get_attempt_for_review(db, attempt_id, teacher)
    answers = {answer.question_id: answer for answer in attempt.answers}
    return AnswerSheet(
        attempt_id=attempt.id,
        exam_id=attempt.exam_id,
        exam_title=attempt.exam.title,
        student_name=attempt.student.full_name,
        status=attempt.status,
        is_locked=attempt.exam.status == ExamStatus.RESULTS_PUBLISHED,
        score=attempt.result.score,
        max_score=attempt.result.max_score,
        pending_count=count_pending(attempt),
        answers=[
            to_reviewed_answer(entry, answers.get(entry.question_id))
            for entry in attempt.exam.exam_questions
        ],
    )


def to_reviewed_answer(entry: ExamQuestion, answer: Answer | None) -> ReviewedAnswer:
    question = entry.question
    return ReviewedAnswer(
        question_id=question.id,
        type=question.type,
        text=question.text,
        student_answer=describe_answer(question, answer),
        correct_answer=describe_correct_answer(question),
        max_marks=entry.marks,
        suggested_marks=answer.suggested_marks if answer else None,
        awarded_marks=answer.awarded_marks if answer else ZERO,
    )


def describe_answer(question: Question, answer: Answer | None) -> str | None:
    """Write the student's answer as text, or return None if there is none."""
    if not is_answered(answer):
        return None
    if question.type == QuestionType.NUMERICAL:
        return format_decimal(answer.numeric_value)
    if question.type == QuestionType.DESCRIPTIVE:
        return answer.text_answer
    return ", ".join(
        option.text for option in question.options if option.id in answer.selected_option_ids
    )


def describe_correct_answer(question: Question) -> str:
    """Write the correct answer as text."""
    if question.type == QuestionType.NUMERICAL:
        text = format_decimal(question.numeric_answer)
        if question.numeric_tolerance:
            text += f" (± {format_decimal(question.numeric_tolerance)})"
        return text
    if question.type == QuestionType.DESCRIPTIVE:
        return question.model_answer
    return ", ".join(option.text for option in question.options if option.is_correct)


def format_decimal(value: Decimal) -> str:
    """Write a number without extra zeros, for example 2.5 instead of 2.500000."""
    return f"{value.normalize():f}"


def set_descriptive_marks(
    db: Session, attempt_id: int, question_id: int, marks: Decimal, teacher: User
) -> AnswerSheet:
    """Save the teacher's final marks for one descriptive answer."""
    attempt = get_attempt_for_review(db, attempt_id, teacher)
    if attempt.exam.status == ExamStatus.RESULTS_PUBLISHED:
        raise ConflictError("The results are published, so marks are locked.")
    entry = next((e for e in attempt.exam.exam_questions if e.question_id == question_id), None)
    answer = next((a for a in attempt.answers if a.question_id == question_id), None)
    if entry is None or not is_answered(answer):
        raise NotFoundError("There is no answer to mark.")
    if entry.question.type != QuestionType.DESCRIPTIVE:
        raise InvalidRequestError("Only descriptive answers are marked by the teacher.")
    if marks > entry.marks:
        raise InvalidRequestError(f"The maximum is {format_decimal(entry.marks)} marks.")
    answer.awarded_marks = marks
    update_result(attempt)
    db.commit()
    return get_answer_sheet(db, attempt_id, teacher)


def get_proctoring_report(db: Session, attempt_id: int, teacher: User) -> ProctoringReport:
    """Return the trust score, every violation and the teacher's decision."""
    attempt = get_attempt_for_review(db, attempt_id, teacher)
    return ProctoringReport(
        trust_score=attempt.trust_score,
        needs_decision=needs_decision(attempt),
        decision=attempt.review_decision,
        note=attempt.review_note,
        is_locked=attempt.exam.status == ExamStatus.RESULTS_PUBLISHED,
        violations=[ViolationResponse.model_validate(item) for item in attempt.violations],
    )


def set_decision(
    db: Session, attempt_id: int, data: DecisionInput, teacher: User
) -> ProctoringReport:
    """Save the teacher's decision about the violations."""
    attempt = get_attempt_for_review(db, attempt_id, teacher)
    if attempt.exam.status == ExamStatus.RESULTS_PUBLISHED:
        raise ConflictError("The results are published, so the decision is locked.")
    if data.decision == ReviewDecision.DISQUALIFIED and not data.note:
        raise InvalidRequestError("Write a reason for the disqualification.")
    attempt.review_decision = data.decision
    attempt.review_note = data.note or None
    db.commit()
    return get_proctoring_report(db, attempt_id, teacher)
