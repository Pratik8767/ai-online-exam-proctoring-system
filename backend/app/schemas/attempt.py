"""Request and response shapes for taking an exam. None of them contains a correct answer."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.models import AttemptStatus, QuestionType, ViolationType
from app.schemas.question import AnswerNumber

AnswerText = Annotated[str, StringConstraints(max_length=20000)]


class AttemptStart(BaseModel):
    exam_id: int
    has_consented: bool


class AttemptResume(BaseModel):
    exam_id: int


class AnswerInput(BaseModel):
    """The complete current answer to one question. Empty values clear it."""

    session_token: str
    selected_option_ids: list[int] = []
    numeric_value: AnswerNumber | None = None
    text_answer: AnswerText | None = None
    is_marked_for_review: bool = False


class SessionRequest(BaseModel):
    """Proves that the request comes from the tab that was opened last."""

    session_token: str


class ViolationInput(SessionRequest):
    """The browser sends only the type. The server sets the time and the points."""

    type: ViolationType


class ViolationReply(BaseModel):
    # False if the same violation was counted a moment ago.
    is_counted: bool


class PaperOption(BaseModel):
    id: int
    text: str


class PaperQuestion(BaseModel):
    """A question as the student sees it."""

    id: int
    type: QuestionType
    text: str
    marks: Decimal
    negative_marks: Decimal
    options: list[PaperOption]


class SavedAnswer(BaseModel):
    question_id: int
    selected_option_ids: list[int]
    numeric_value: Decimal | None
    text_answer: str | None
    is_marked_for_review: bool


class AttemptTime(BaseModel):
    status: AttemptStatus
    seconds_remaining: float


class AttemptState(AttemptTime):
    """Everything the exam page needs to start or continue."""

    id: int
    exam_title: str
    proctoring_enabled: bool
    deadline_at: datetime
    session_token: str
    questions: list[PaperQuestion]
    answers: list[SavedAnswer]
