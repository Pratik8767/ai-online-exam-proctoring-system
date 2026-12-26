"""Marking rules. See "Marking rules" in planning/03_DATABASE.md."""

from decimal import ROUND_HALF_UP, Decimal

from app.models import Answer, Attempt, ExamQuestion, Question, QuestionType, Result
from app.services.suggestion_service import suggest_marks

ZERO = Decimal("0")
TWO_PLACES = Decimal("0.01")


def is_answered(answer: Answer | None) -> bool:
    """Check whether the student gave any answer."""
    if answer is None:
        return False
    has_text = bool(answer.text_answer and answer.text_answer.strip())
    return bool(answer.selected_option_ids) or answer.numeric_value is not None or has_text


def is_correct(question: Question, answer: Answer) -> bool:
    """Check an answered objective question."""
    if question.type == QuestionType.NUMERICAL:
        return abs(answer.numeric_value - question.numeric_answer) <= question.numeric_tolerance
    correct_ids = {option.id for option in question.options if option.is_correct}
    return set(answer.selected_option_ids) == correct_ids


def grade_answer(entry: ExamQuestion, answer: Answer) -> Decimal | None:
    """Return the marks, or None if the teacher must decide them."""
    if not is_answered(answer):
        return ZERO
    if entry.question.type == QuestionType.DESCRIPTIVE:
        return None
    return entry.marks if is_correct(entry.question, answer) else -entry.negative_marks


def grade_attempt(attempt: Attempt) -> None:
    """Mark every objective answer and calculate the first result."""
    entries = {entry.question_id: entry for entry in attempt.exam.exam_questions}
    for answer in attempt.answers:
        entry = entries[answer.question_id]
        answer.awarded_marks = grade_answer(entry, answer)
        if answer.awarded_marks is None:
            # Only a hint. The teacher still has to save the final marks.
            question = entry.question
            answer.suggested_marks = suggest_marks(
                answer.text_answer, question.model_answer, question.keywords, entry.marks
            )
    update_result(attempt)


def count_pending(attempt: Attempt) -> int:
    """Count the answers of a graded attempt that wait for the teacher."""
    return sum(answer.awarded_marks is None for answer in attempt.answers)


def update_result(attempt: Attempt) -> None:
    """Recalculate the total. Answers that wait for the teacher count as zero."""
    score = sum((answer.awarded_marks or ZERO for answer in attempt.answers), ZERO)
    max_score = sum((entry.marks for entry in attempt.exam.exam_questions), ZERO)
    percentage = max(score * 100 / max_score, ZERO).quantize(TWO_PLACES, ROUND_HALF_UP)
    if attempt.result is None:
        attempt.result = Result()
    attempt.result.score = score
    attempt.result.max_score = max_score
    attempt.result.percentage = percentage
    attempt.result.is_passed = percentage >= attempt.exam.pass_percentage
