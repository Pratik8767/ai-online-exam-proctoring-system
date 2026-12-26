"""Calculations for charts and reports. Disqualified attempts are left out."""

from collections import defaultdict
from collections.abc import Iterable
from decimal import Decimal

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models import (
    Attempt,
    AttemptStatus,
    Difficulty,
    Exam,
    ExamQuestion,
    ExamStatus,
    ReviewDecision,
    User,
    Violation,
    ViolationType,
)
from app.schemas.analytics import (
    ExamAnalytics,
    QuestionAnalysis,
    ScoreBand,
    ScorePoint,
    StudentAnalytics,
    SubjectAverage,
    SystemOverview,
    TopicScore,
    ViolationCount,
)
from app.services.exam_service import get_own_exam
from app.services.grading_service import ZERO, count_pending

WEAK_TOPIC_LIMIT = 50
# A question is easy if students get at least this share of its marks on average.
EASY_LIMIT = 70
MEDIUM_LIMIT = 40
SCORE_BANDS = ["0-19", "20-39", "40-59", "60-79", "80-100"]


def select_counted_attempts() -> Select:
    """Start a query for finished attempts that count."""
    return (
        select(Attempt)
        .join(Exam)
        .where(
            Attempt.status != AttemptStatus.IN_PROGRESS,
            Attempt.review_decision != ReviewDecision.DISQUALIFIED,
        )
    )


def calculate_percentage(score: Decimal, max_score: Decimal) -> float:
    """Return a percentage that is never negative."""
    return round(float(max(score, ZERO) * 100 / max_score), 1)


def calculate_average(values: Iterable[float]) -> float | None:
    """Return the average, or None if there are no values."""
    numbers = list(values)
    return round(sum(numbers) / len(numbers), 1) if numbers else None


def calculate_pass_rate(attempts: list[Attempt]) -> float | None:
    return calculate_average(100.0 if attempt.result.is_passed else 0.0 for attempt in attempts)


# Student


def get_student_analytics(db: Session, student: User) -> StudentAnalytics:
    """Return the score trend and topic strengths from published results."""
    query = (
        select_counted_attempts()
        .where(Attempt.student_id == student.id, Exam.status == ExamStatus.RESULTS_PUBLISHED)
        .order_by(Attempt.submitted_at)
    )
    attempts = list(db.scalars(query))
    scores = [
        ScorePoint(
            exam_title=attempt.exam.title,
            submitted_at=attempt.submitted_at,
            percentage=float(attempt.result.percentage),
        )
        for attempt in attempts
    ]
    return StudentAnalytics(scores=scores, topics=calculate_topics(attempts))


def calculate_topics(attempts: list[Attempt]) -> list[TopicScore]:
    """Add up the marks of each topic, weakest topic first."""
    entries_by_topic: dict[tuple[str, str], list[tuple[ExamQuestion, Decimal]]] = defaultdict(list)
    for attempt in attempts:
        marks = {answer.question_id: answer.awarded_marks for answer in attempt.answers}
        for entry in attempt.exam.exam_questions:
            # "Joins" and "joins" are the same topic.
            key = (attempt.exam.subject.name, entry.question.topic.lower())
            entries_by_topic[key].append((entry, marks.get(entry.question_id) or ZERO))

    topics = []
    for (subject_name, _topic), items in entries_by_topic.items():
        score = sum((awarded for _entry, awarded in items), ZERO)
        max_score = sum((entry.marks for entry, _awarded in items), ZERO)
        percentage = calculate_percentage(score, max_score)
        topics.append(
            TopicScore(
                subject_name=subject_name,
                topic=items[0][0].question.topic,
                question_count=len(items),
                percentage=percentage,
                is_weak=percentage < WEAK_TOPIC_LIMIT,
            )
        )
    return sorted(topics, key=lambda topic: (topic.percentage, topic.topic))


# Teacher


def get_exam_analytics(db: Session, exam_id: int, teacher: User) -> ExamAnalytics:
    """Return the score distribution and the real difficulty of every question."""
    exam = get_own_exam(db, exam_id, teacher)
    attempts = list(db.scalars(select_counted_attempts().where(Attempt.exam_id == exam.id)))
    percentages = [float(attempt.result.percentage) for attempt in attempts]
    return ExamAnalytics(
        exam_title=exam.title,
        attempt_count=len(attempts),
        pending_count=sum(count_pending(attempt) for attempt in attempts),
        average_percentage=calculate_average(percentages),
        pass_rate=calculate_pass_rate(attempts),
        score_bands=count_score_bands(percentages),
        questions=[analyse_question(entry, attempts) for entry in exam.exam_questions],
    )


def count_score_bands(percentages: list[float]) -> list[ScoreBand]:
    """Count the students in five equal bands. 100 belongs to the last one."""
    counts = [0] * len(SCORE_BANDS)
    for percentage in percentages:
        counts[min(int(percentage // 20), len(SCORE_BANDS) - 1)] += 1
    return [
        ScoreBand(label=label, student_count=count) for label, count in zip(SCORE_BANDS, counts)
    ]


def analyse_question(entry: ExamQuestion, attempts: list[Attempt]) -> QuestionAnalysis:
    """Compare the expected difficulty with the marks that students really got."""
    percentages = []
    for attempt in attempts:
        answer = next((a for a in attempt.answers if a.question_id == entry.question_id), None)
        marks = answer.awarded_marks if answer else ZERO
        # An answer that waits for the teacher is not counted yet.
        if marks is not None:
            percentages.append(calculate_percentage(marks, entry.marks))
    average = calculate_average(percentages)
    return QuestionAnalysis(
        text=entry.question.text,
        topic=entry.question.topic,
        expected_difficulty=entry.question.difficulty,
        average_percentage=average,
        actual_difficulty=None if average is None else find_difficulty(average),
    )


def find_difficulty(average_percentage: float) -> Difficulty:
    if average_percentage >= EASY_LIMIT:
        return Difficulty.EASY
    return Difficulty.MEDIUM if average_percentage >= MEDIUM_LIMIT else Difficulty.HARD


# Admin


def get_system_overview(db: Session) -> SystemOverview:
    """Return totals for the whole system. Averages use published results only."""
    published = list(
        db.scalars(
            select_counted_attempts().where(Exam.status == ExamStatus.RESULTS_PUBLISHED)
        )
    )
    exam_count = db.scalar(
        select(func.count()).select_from(Exam).where(Exam.status != ExamStatus.DRAFT)
    )
    return SystemOverview(
        exam_count=exam_count or 0,
        attempt_count=db.scalar(select(func.count()).select_from(Attempt)) or 0,
        average_percentage=calculate_average(float(a.result.percentage) for a in published),
        pass_rate=calculate_pass_rate(published),
        subjects=calculate_subject_averages(published),
        violations=count_violations(db),
    )


def calculate_subject_averages(attempts: list[Attempt]) -> list[SubjectAverage]:
    percentages: dict[str, list[float]] = defaultdict(list)
    for attempt in attempts:
        percentages[attempt.exam.subject.name].append(float(attempt.result.percentage))
    return [
        SubjectAverage(subject_name=name, average_percentage=calculate_average(values))
        for name, values in sorted(percentages.items())
    ]


def count_violations(db: Session) -> list[ViolationCount]:
    """Count every violation type, including types that never happened."""
    query = select(Violation.type, func.count()).group_by(Violation.type)
    counts = {violation_type: count for violation_type, count in db.execute(query)}
    return [ViolationCount(type=item, count=counts.get(item, 0)) for item in ViolationType]
