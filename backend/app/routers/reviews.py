"""Answer sheet API, for teachers only."""

from fastapi import APIRouter

from app.core.dependencies import DbSession, TeacherUser
from app.schemas.result import AnswerSheet, MarksInput
from app.services import review_service

router = APIRouter(prefix="/api/reviews", tags=["Reviews"])


@router.get("/attempts/{attempt_id}")
def get_answer_sheet(attempt_id: int, teacher: TeacherUser, db: DbSession) -> AnswerSheet:
    return review_service.get_answer_sheet(db, attempt_id, teacher)


@router.put("/attempts/{attempt_id}/questions/{question_id}")
def set_marks(
    attempt_id: int, question_id: int, data: MarksInput, teacher: TeacherUser, db: DbSession
) -> AnswerSheet:
    return review_service.set_descriptive_marks(db, attempt_id, question_id, data.marks, teacher)
