"""Suggests marks for descriptive answers by comparing them with the model answer.

Suggested marks = 70% text similarity + 30% keyword match. The method compares
words, not meaning, so the teacher always makes the final decision.
"""

import re
from decimal import ROUND_HALF_UP, Decimal

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SIMILARITY_WEIGHT = 0.7
KEYWORD_WEIGHT = 0.3


def suggest_marks(
    answer: str, model_answer: str, keywords: str | None, max_marks: Decimal
) -> Decimal:
    """Return the suggested marks, rounded to the nearest half mark."""
    score = calculate_similarity(answer, model_answer)
    if keywords:
        keyword_score = calculate_keyword_match(answer, keywords)
        score = SIMILARITY_WEIGHT * score + KEYWORD_WEIGHT * keyword_score
    half_marks = (Decimal(str(score)) * max_marks * 2).quantize(Decimal("1"), ROUND_HALF_UP)
    return min(half_marks / 2, max_marks)


def calculate_similarity(answer: str, model_answer: str) -> float:
    """Compare two texts with TF-IDF and cosine similarity. 1 means the same words."""
    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        vectors = vectorizer.fit_transform([model_answer, answer])
    except ValueError:
        # Neither text has a usable word.
        return 0.0
    similarity = float(cosine_similarity(vectors[0], vectors[1])[0][0])
    return min(max(similarity, 0.0), 1.0)


def calculate_keyword_match(answer: str, keywords: str) -> float:
    """Return the share of keywords that appear in the answer as whole words."""
    words = [word.strip() for word in keywords.split(",") if word.strip()]
    found = [
        word
        for word in words
        if re.search(rf"(?<!\w){re.escape(word)}(?!\w)", answer, re.IGNORECASE)
    ]
    return len(found) / len(words) if words else 0.0
