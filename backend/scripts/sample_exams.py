"""Adds made-up students, questions and exams, so the demo has results and charts.

Exams go through the same services as real ones. Marks, ranks, trust scores and
suggestions therefore follow the real rules. Only the times are moved to the past.
"""

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from functools import cache
from pathlib import Path
from random import Random

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import utc_now
from app.models import (
    Attempt,
    Difficulty,
    Exam,
    Question,
    QuestionType,
    ReviewDecision,
    Subject,
    User,
    UserRole,
    ViolationType,
)
from app.schemas.attempt import AnswerInput
from app.schemas.exam import ExamInput, ExamQuestionInput
from app.schemas.result import DecisionInput
from app.schemas.user import UserCreate
from app.services import (
    attempt_service,
    exam_service,
    question_import_service,
    result_service,
    review_service,
    user_service,
    violation_service,
)

DATA_FOLDER = Path(__file__).parent / "sample_data"
SAMPLE_PASSWORD = "Student@123"

# Chance to know the answer of a medium question. Demo Student is added separately.
SAMPLE_STUDENTS = {
    "Aarav Sharma": 0.95,
    "Diya Patel": 0.9,
    "Rohan Kulkarni": 0.8,
    "Sneha Joshi": 0.75,
    "Kabir Khan": 0.7,
    "Ananya Iyer": 0.6,
    "Vivaan Deshmukh": 0.5,
    "Meera Nair": 0.4,
    "Arjun Verma": 0.3,
}
DEMO_STUDENT_SKILL = 0.8
# A clear weak topic makes the progress page of Demo Student useful.
DEMO_STUDENT_WEAK_TOPIC = "SQL joins"
SKILL_CHANGE = {Difficulty.EASY: 0.15, Difficulty.MEDIUM: 0, Difficulty.HARD: -0.15}

OBJECTIVE_MARKS = {"marks": 2, "negative_marks": Decimal("0.5")}
DESCRIPTIVE_MARKS = {"marks": 5}
# The teacher's marks for a good, an average and a poor written answer.
TEACHER_MARKS = [Decimal("4.5"), Decimal("3"), Decimal("1")]
# Attempts of the unfinished exam that wait for marks.
UNMARKED_COUNT = 2


@dataclass
class PastExam:
    title: str
    subject_code: str
    topics: tuple[str, ...]
    days_ago: int
    is_published: bool = True


PAST_EXAMS = [
    PastExam("DBMS Unit Test 1", "DBMS", ("Keys", "Normalization"), 60),
    PastExam("OS Unit Test 1", "OS", ("Processes", "Scheduling"), 48),
    PastExam("DBMS Unit Test 2", "DBMS", ("SQL joins", "Transactions"), 35),
    PastExam("Python Unit Test 1", "PY", ("Basics", "Functions"), 21),
    PastExam("DBMS Mid Term", "DBMS", ("Keys", "Normalization", "SQL joins", "Transactions"), 10),
    # Left unfinished, so the teacher can mark answers and publish during the demo.
    PastExam("OS Unit Test 2", "OS", ("Memory", "Deadlock"), 1, is_published=False),
]


def add_sample_data(db: Session, teacher: User, demo_student: User) -> bool:
    """Add everything once. Return False if the database already has an exam."""
    if db.scalar(select(Exam.id).limit(1)) is not None:
        return False
    # A fixed start value gives the same answers and marks on every computer.
    random = Random(7)
    import_sample_questions(db, teacher)
    skills = {demo_student: DEMO_STUDENT_SKILL} | add_sample_students(db)
    for plan in PAST_EXAMS:
        add_past_exam(db, plan, teacher, skills, random)
    add_open_exam(db, teacher, demo_student)
    return True


def import_sample_questions(db: Session, teacher: User) -> None:
    """Fill the question bank through the normal file import."""
    content = (DATA_FOLDER / "questions.csv").read_bytes()
    report = question_import_service.import_questions(db, "questions.csv", content, teacher)
    if report.errors:
        raise RuntimeError(f"Sample questions could not be imported: {report.errors}")


def add_sample_students(db: Session) -> dict[User, float]:
    """Create the made-up students and return their skills."""
    skills = {}
    for name, skill in SAMPLE_STUDENTS.items():
        email = f"{name.lower().replace(' ', '.')}@example.com"
        student = db.scalar(select(User).where(User.email == email))
        if student is None:
            data = UserCreate(
                full_name=name, email=email, password=SAMPLE_PASSWORD, role=UserRole.STUDENT
            )
            student = user_service.create_user(db, data)
        skills[student] = skill
    return skills


def add_past_exam(
    db: Session, plan: PastExam, teacher: User, skills: dict[User, float], random: Random
) -> None:
    """Let every student take the exam, then move it to the past."""
    query = (
        select(Question)
        .join(Subject)
        .where(Subject.code == plan.subject_code, Question.topic.in_(plan.topics))
        .order_by(Question.id)
    )
    questions = list(db.scalars(query))
    exam = create_published_exam(db, plan.title, questions, list(skills), teacher)
    attempts = [
        take_exam(db, exam, student, questions, skill, random)
        for student, skill in skills.items()
    ]
    add_violations(db, attempts)
    for attempt in attempts:
        attempt_service.submit_attempt(db, attempt.id, attempt.session_token, attempt.student)
    if plan.is_published:
        mark_written_answers(db, attempts, teacher)
        clear_low_trust_scores(db, attempts, teacher)
        result_service.publish_results(db, exam.id, teacher)
    else:
        mark_written_answers(db, attempts[:-UNMARKED_COUNT], teacher)
    move_to_past(db, exam, attempts, plan.days_ago, random)


def create_published_exam(
    db: Session,
    title: str,
    questions: list[Question],
    students: list[User],
    teacher: User,
    open_days: int = 1,
) -> Exam:
    """Create an exam that is open now."""
    now = utc_now()
    data = ExamInput(
        title=title,
        subject_id=questions[0].subject_id,
        instructions="Read each question carefully. Wrong objective answers lose marks.",
        starts_at=now,
        ends_at=now + timedelta(days=open_days),
        duration_minutes=30,
        pass_percentage=Decimal("40"),
    )
    exam = exam_service.create_exam(db, data, teacher)
    entries = [
        ExamQuestionInput(
            question_id=question.id,
            **(
                DESCRIPTIVE_MARKS
                if question.type == QuestionType.DESCRIPTIVE
                else OBJECTIVE_MARKS
            ),
        )
        for question in questions
    ]
    exam_service.set_questions(db, exam.id, entries, teacher)
    exam_service.set_students(db, exam.id, [student.id for student in students], teacher)
    return exam_service.publish_exam(db, exam.id, teacher)


def take_exam(
    db: Session,
    exam: Exam,
    student: User,
    questions: list[Question],
    skill: float,
    random: Random,
) -> Attempt:
    """Answer the questions. Better students give more correct answers."""
    attempt = attempt_service.start_attempt(db, exam.id, True, student)
    for question in questions:
        knows_answer = random.random() < get_chance(student, question, skill)
        answer = AnswerInput(session_token=attempt.session_token)
        if question.type == QuestionType.DESCRIPTIVE:
            quality = 0 if knows_answer else random.choice((1, 2))
            answer.text_answer = load_written_answers()[question.text][quality]
        elif question.type == QuestionType.NUMERICAL:
            answer.numeric_value = question.numeric_answer + (0 if knows_answer else 1)
        else:
            answer.selected_option_ids = choose_options(question, knows_answer)
        attempt_service.save_answer(db, attempt.id, question.id, answer, student)
    return attempt


@cache
def load_written_answers() -> dict[str, list[str]]:
    """Return a good, an average and a poor answer for each descriptive question."""
    content = (DATA_FOLDER / "written-answers.json").read_text(encoding="utf-8")
    return json.loads(content)


def get_chance(student: User, question: Question, skill: float) -> float:
    """Return the chance that the student knows the answer."""
    is_demo_student = student.full_name not in SAMPLE_STUDENTS
    if is_demo_student and question.topic == DEMO_STUDENT_WEAK_TOPIC:
        return 0.1
    return skill + SKILL_CHANGE[question.difficulty]


def choose_options(question: Question, knows_answer: bool) -> list[int]:
    """Return all correct options, or one wrong option."""
    if knows_answer:
        return [option.id for option in question.options if option.is_correct]
    return [next(option.id for option in question.options if not option.is_correct)]


def add_violations(db: Session, attempts: list[Attempt]) -> None:
    """Give a few attempts alerts. The last student breaks every rule."""
    alerts = {
        3: [ViolationType.TAB_SWITCH],
        5: [ViolationType.FACE_MISSING, ViolationType.COPY_PASTE],
        len(attempts) - 1: list(ViolationType),
    }
    for index, violation_types in alerts.items():
        attempt = attempts[index]
        for violation_type in violation_types:
            violation_service.record_violation(
                db, attempt, violation_type, attempt.session_token
            )


def mark_written_answers(db: Session, attempts: list[Attempt], teacher: User) -> None:
    """Save the teacher's marks for every descriptive answer."""
    marks_by_text = {
        text: marks
        for answers in load_written_answers().values()
        for text, marks in zip(answers, TEACHER_MARKS)
    }
    for attempt in attempts:
        for answer in list(attempt.answers):
            if answer.text_answer:
                review_service.set_descriptive_marks(
                    db, attempt.id, answer.question_id, marks_by_text[answer.text_answer], teacher
                )


def clear_low_trust_scores(db: Session, attempts: list[Attempt], teacher: User) -> None:
    """Accept the attempts that had many alerts."""
    for attempt in attempts:
        if violation_service.needs_decision(attempt):
            decision = DecisionInput(
                decision=ReviewDecision.CLEARED, note="Student explained the alerts."
            )
            review_service.set_decision(db, attempt.id, decision, teacher)


def move_to_past(
    db: Session, exam: Exam, attempts: list[Attempt], days_ago: int, random: Random
) -> None:
    """Replace the current times with realistic earlier ones."""
    today_at_ten = datetime.now().astimezone().replace(hour=10, minute=0, second=0, microsecond=0)
    exam.starts_at = today_at_ten - timedelta(days=days_ago)
    exam.ends_at = exam.starts_at + timedelta(hours=1)
    if exam.results_published_at:
        exam.results_published_at = exam.starts_at + timedelta(days=1)
    for attempt in attempts:
        attempt.started_at = exam.starts_at + timedelta(minutes=random.randint(0, 10))
        attempt.consent_at = attempt.started_at
        attempt.deadline_at = attempt.started_at + timedelta(minutes=exam.duration_minutes)
        attempt.submitted_at = attempt.started_at + timedelta(minutes=random.randint(15, 29))
        attempt.last_seen_at = attempt.submitted_at
        for answer in attempt.answers:
            answer.saved_at = attempt.submitted_at
        for number, violation in enumerate(attempt.violations, start=1):
            violation.occurred_at = attempt.started_at + timedelta(minutes=2 * number)
    db.commit()


def add_open_exam(db: Session, teacher: User, demo_student: User) -> None:
    """Add a short exam with one question of each type, ready for Demo Student."""
    query = (
        select(Question).join(Subject).where(Subject.code == "DBMS").order_by(Question.id)
    )
    first_by_type: dict[QuestionType, Question] = {}
    for question in db.scalars(query):
        first_by_type.setdefault(question.type, question)
    create_published_exam(
        db,
        "DBMS Demo Exam",
        list(first_by_type.values()),
        [demo_student],
        teacher,
        open_days=60,
    )
