"""Data for charts and reports. Each role sees only its own area."""

from fastapi import APIRouter

from app.core.dependencies import AdminUser, DbSession, StudentUser, TeacherUser
from app.schemas.analytics import ExamAnalytics, StudentAnalytics, SystemOverview
from app.services import analytics_service

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/me")
def get_my_analytics(student: StudentUser, db: DbSession) -> StudentAnalytics:
    return analytics_service.get_student_analytics(db, student)


@router.get("/exams/{exam_id}")
def get_exam_analytics(exam_id: int, teacher: TeacherUser, db: DbSession) -> ExamAnalytics:
    return analytics_service.get_exam_analytics(db, exam_id, teacher)


@router.get("/overview")
def get_overview(_admin: AdminUser, db: DbSession) -> SystemOverview:
    return analytics_service.get_system_overview(db)
