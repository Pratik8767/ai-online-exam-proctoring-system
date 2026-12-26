"""Result API. Teachers publish results and students see their own."""

from fastapi import APIRouter, Response

from app.core.dependencies import DbSession, StudentUser, TeacherUser
from app.schemas.result import ExamResults, StudentResult
from app.services import result_service, scorecard_service

router = APIRouter(prefix="/api/results", tags=["Results"])


@router.get("/exams/{exam_id}")
def get_exam_results(exam_id: int, teacher: TeacherUser, db: DbSession) -> ExamResults:
    return result_service.get_exam_results(db, exam_id, teacher)


@router.post("/exams/{exam_id}/publish")
def publish_results(exam_id: int, teacher: TeacherUser, db: DbSession) -> ExamResults:
    return result_service.publish_results(db, exam_id, teacher)


@router.get("/{attempt_id}")
def get_student_result(attempt_id: int, student: StudentUser, db: DbSession) -> StudentResult:
    return result_service.get_student_result(db, attempt_id, student)


@router.get("/{attempt_id}/scorecard")
def download_scorecard(attempt_id: int, student: StudentUser, db: DbSession) -> Response:
    result = result_service.get_student_result(db, attempt_id, student)
    headers = {"Content-Disposition": f'attachment; filename="scorecard-{attempt_id}.pdf"'}
    content = scorecard_service.create_scorecard(result)
    return Response(content, media_type="application/pdf", headers=headers)
