"""Subject API. Admins edit subjects and teachers read them."""

from fastapi import APIRouter

from app.core.dependencies import AdminUser, DbSession, StaffUser
from app.models import Subject, UserRole
from app.schemas.subject import SubjectCreate, SubjectResponse, SubjectUpdate
from app.services import subject_service

router = APIRouter(prefix="/api/subjects", tags=["Subjects"])


@router.get("", response_model=list[SubjectResponse])
def list_subjects(user: StaffUser, db: DbSession) -> list[Subject]:
    """Return all subjects to admins and only active ones to teachers."""
    return subject_service.list_subjects(db, include_inactive=user.role == UserRole.ADMIN)


@router.post("", response_model=SubjectResponse, status_code=201)
def create_subject(data: SubjectCreate, _admin: AdminUser, db: DbSession) -> Subject:
    return subject_service.create_subject(db, data)


@router.patch("/{subject_id}", response_model=SubjectResponse)
def update_subject(
    subject_id: int, data: SubjectUpdate, _admin: AdminUser, db: DbSession
) -> Subject:
    return subject_service.update_subject(db, subject_id, data)
