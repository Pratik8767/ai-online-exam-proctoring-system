"""Suggested marks tests."""

from decimal import Decimal

import pytest

from app.services import suggestion_service
from app.services.suggestion_service import calculate_keyword_match, suggest_marks

MODEL = "An operating system manages hardware resources and runs application programs."
KEYWORDS = "hardware, programs, operating system"
MAX = Decimal("5")


def test_same_answer_gets_full_marks() -> None:
    assert suggest_marks(MODEL, MODEL, KEYWORDS, MAX) == 5
    assert suggest_marks(MODEL.upper(), MODEL, None, MAX) == 5


@pytest.mark.parametrize("answer", ["Bananas are yellow fruit", "the and of", "?!", "a"])
def test_unrelated_answer_gets_zero(answer: str) -> None:
    assert suggest_marks(answer, MODEL, KEYWORDS, MAX) == 0


def test_better_answer_gets_more_marks() -> None:
    good = suggest_marks("It manages hardware resources and programs", MODEL, KEYWORDS, MAX)
    weak = suggest_marks("It manages things", MODEL, KEYWORDS, MAX)
    assert 0 < weak < good < 5


def test_formula_is_70_percent_similarity_and_30_percent_keywords(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(suggestion_service, "calculate_similarity", lambda *_: 0.5)
    answer = "hardware"
    # (0.7 x 0.5 + 0.3 x 1/3) x 10 = 4.5
    assert suggest_marks(answer, MODEL, KEYWORDS, Decimal("10")) == Decimal("4.5")
    assert suggest_marks(answer, MODEL, None, Decimal("10")) == 5


def test_marks_never_exceed_the_maximum() -> None:
    assert suggest_marks(MODEL, MODEL, KEYWORDS, Decimal("0.75")) == Decimal("0.75")


def test_keywords_match_whole_words_only() -> None:
    assert calculate_keyword_match("The programs run", "program") == 0
    assert calculate_keyword_match("I like C++ and SQL.", "c++, sql, java, c#") == 0.5


def test_text_without_usable_words() -> None:
    assert suggest_marks("the of", "and the", None, MAX) == 0
