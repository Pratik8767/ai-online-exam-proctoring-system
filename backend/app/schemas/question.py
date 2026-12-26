"""Request and response shapes for the question bank."""

from decimal import Decimal
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.models import Difficulty, QuestionType
from app.schemas.common import Name

MIN_OPTIONS = 2
MAX_OPTIONS = 6
CHOICE_TYPES = {
    QuestionType.SINGLE_CHOICE,
    QuestionType.MULTIPLE_CHOICE,
    QuestionType.TRUE_FALSE,
}

QuestionText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)
]
OptionText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=10000)]
AnswerNumber = Annotated[Decimal, Field(max_digits=18, decimal_places=6)]


class OptionInput(BaseModel):
    text: OptionText
    is_correct: bool = False


class QuestionInput(BaseModel):
    """A complete question. Answer fields of other question types are cleared."""

    subject_id: int
    topic: Name
    difficulty: Difficulty
    type: QuestionType
    text: QuestionText
    options: list[OptionInput] = []
    numeric_answer: AnswerNumber | None = None
    numeric_tolerance: Annotated[AnswerNumber, Field(ge=0)] | None = None
    model_answer: LongText | None = None
    keywords: LongText | None = None

    @model_validator(mode="after")
    def check_answer(self) -> Self:
        """Require the answer that matches the question type."""
        if self.type in CHOICE_TYPES:
            self.check_options()
        else:
            self.options = []

        if self.type == QuestionType.NUMERICAL:
            if self.numeric_answer is None:
                raise ValueError("Enter the correct number.")
            self.numeric_tolerance = self.numeric_tolerance or Decimal("0")
        else:
            self.numeric_answer = self.numeric_tolerance = None

        if self.type == QuestionType.DESCRIPTIVE:
            if not self.model_answer:
                raise ValueError("Enter a model answer.")
            self.keywords = clean_keywords(self.keywords)
        else:
            self.model_answer = self.keywords = None
        return self

    def check_options(self) -> None:
        """Apply the option rules of choice-based questions."""
        texts = [option.text for option in self.options]
        correct_count = sum(option.is_correct for option in self.options)
        if self.type == QuestionType.TRUE_FALSE and texts != ["True", "False"]:
            raise ValueError("The options must be True and False.")
        if not MIN_OPTIONS <= len(texts) <= MAX_OPTIONS:
            raise ValueError(f"Enter {MIN_OPTIONS} to {MAX_OPTIONS} options.")
        if len(set(texts)) != len(texts):
            raise ValueError("Two options have the same text.")
        if self.type == QuestionType.MULTIPLE_CHOICE:
            if correct_count == 0:
                raise ValueError("Mark at least one option as correct.")
        elif correct_count != 1:
            raise ValueError("Mark exactly one option as correct.")


def clean_keywords(keywords: str | None) -> str | None:
    """Tidy a comma-separated list and remove repeated words."""
    words = [word.strip().lower() for word in (keywords or "").split(",")]
    return ", ".join(dict.fromkeys(word for word in words if word)) or None


class OptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    is_correct: bool


class QuestionResponse(BaseModel):
    """A question with its answer. For teachers only, never for students."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: int
    created_by: int
    topic: str
    difficulty: Difficulty
    type: QuestionType
    text: str
    options: list[OptionResponse]
    numeric_answer: Decimal | None
    numeric_tolerance: Decimal | None
    model_answer: str | None
    keywords: str | None


class QuestionPage(BaseModel):
    items: list[QuestionResponse]
    total: int


class ImportRowError(BaseModel):
    row: int
    message: str


class ImportReport(BaseModel):
    """Either every row was imported or none was."""

    imported_count: int
    errors: list[ImportRowError]
