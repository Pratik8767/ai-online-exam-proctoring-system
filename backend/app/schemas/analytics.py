"""Response shapes for charts and reports. All percentages are between 0 and 100."""

from datetime import datetime

from pydantic import BaseModel

from app.models import Difficulty, ViolationType


class ScorePoint(BaseModel):
    exam_title: str
    submitted_at: datetime
    percentage: float


class TopicScore(BaseModel):
    subject_name: str
    topic: str
    question_count: int
    percentage: float
    is_weak: bool


class StudentAnalytics(BaseModel):
    scores: list[ScorePoint]
    topics: list[TopicScore]


class QuestionAnalysis(BaseModel):
    """How well the students answered one question."""

    text: str
    topic: str
    expected_difficulty: Difficulty
    # Empty until at least one answer has marks.
    average_percentage: float | None
    actual_difficulty: Difficulty | None


class ScoreBand(BaseModel):
    label: str
    student_count: int


class ExamAnalytics(BaseModel):
    exam_title: str
    attempt_count: int
    pending_count: int
    average_percentage: float | None
    pass_rate: float | None
    score_bands: list[ScoreBand]
    questions: list[QuestionAnalysis]


class SubjectAverage(BaseModel):
    subject_name: str
    average_percentage: float


class ViolationCount(BaseModel):
    type: ViolationType
    count: int


class SystemOverview(BaseModel):
    exam_count: int
    attempt_count: int
    average_percentage: float | None
    pass_rate: float | None
    subjects: list[SubjectAverage]
    violations: list[ViolationCount]
