"""Request and response shapes for exams."""

from datetime import datetime, timedelta
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.models import AttemptStatus, ExamStatus, QuestionType
from app.schemas.question import LongText

MAX_DURATION_MINUTES = 600

ExamTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Marks = Annotated[Decimal, Field(le=1000, decimal_places=2)]


class ExamTiming(StrEnum):
    """Calculated from the exam times and never stored."""

    UPCOMING = "upcoming"
    LIVE = "live"
    ENDED = "ended"


class ExamInput(BaseModel):
    title: ExamTitle
    subject_id: int
    instructions: LongText | None = None
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    duration_minutes: int = Field(ge=1, le=MAX_DURATION_MINUTES)
    pass_percentage: Decimal = Field(ge=0, le=100, decimal_places=2)
    proctoring_enabled: bool = True

    @model_validator(mode="after")
    def check_times(self) -> Self:
        """The window must be long enough for the full duration."""
        if self.ends_at <= self.starts_at:
            raise ValueError("The closing time must be after the opening time.")
        if self.ends_at - self.starts_at < timedelta(minutes=self.duration_minutes):
            raise ValueError("The time window is shorter than the exam duration.")
        return self


class ExamQuestionInput(BaseModel):
    question_id: int
    marks: Marks = Field(gt=0)
    negative_marks: Marks = Field(default=Decimal("0"), ge=0)

    @model_validator(mode="after")
    def check_marks(self) -> Self:
        if self.negative_marks > self.marks:
            raise ValueError("Negative marks cannot be more than the marks.")
        return self


class ExamQuestionsInput(BaseModel):
    """The complete list of questions. It replaces the earlier list."""

    questions: list[ExamQuestionInput] = Field(max_length=200)


class ExamStudentsInput(BaseModel):
    """The complete list of students. It replaces the earlier list."""

    student_ids: list[int]


class ExamSummary(BaseModel):
    id: int
    title: str
    subject_name: str
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int
    status: ExamStatus
    timing: ExamTiming
    question_count: int
    student_count: int
    total_marks: Decimal


class ExamQuestionResponse(BaseModel):
    question_id: int
    text: str
    topic: str
    type: QuestionType
    marks: Decimal
    negative_marks: Decimal


class ExamDetail(ExamSummary):
    subject_id: int
    instructions: str | None
    pass_percentage: Decimal
    proctoring_enabled: bool
    questions: list[ExamQuestionResponse]
    student_ids: list[int]


class StudentChoice(BaseModel):
    """A student whom the teacher can assign."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str


class AssignedExam(BaseModel):
    """What a student may know about an exam outside the exam screen."""

    id: int
    title: str
    subject_name: str
    instructions: str | None
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int
    timing: ExamTiming
    question_count: int
    total_marks: Decimal
    proctoring_enabled: bool
    attempt_id: int | None
    attempt_status: AttemptStatus | None
    results_published: bool
