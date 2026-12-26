"""Live monitoring API, for teachers only. New alerts arrive over the WebSocket."""

from fastapi import APIRouter

from app.core.dependencies import DbSession, TeacherUser
from app.schemas.monitoring import MonitoringState
from app.services import monitoring_service

router = APIRouter(prefix="/api/monitoring", tags=["Monitoring"])


@router.get("/exams/{exam_id}")
def get_monitoring_state(exam_id: int, teacher: TeacherUser, db: DbSession) -> MonitoringState:
    return monitoring_service.get_monitoring_state(db, exam_id, teacher)
