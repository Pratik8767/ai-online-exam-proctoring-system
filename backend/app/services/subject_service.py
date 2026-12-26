"""Rules for managing subjects."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Subject
from app.schemas.subject import SubjectCreate, SubjectUpdate


def list_subjects(db: Session, include_inactive: bool) -> list[Subject]:
    """Return subjects in name order."""
    query = select(Subject).order_by(Subject.name)
    if not include_inactive:
        query = query.where(Subject.is_active.is_(True))
    return list(db.scalars(query))


def get_active_subject(db: Session, subject_id: int) -> Subject:
    """Return a subject that can be used for new questions and exams."""
    subject = db.get(Subject, subject_id)
    if subject is None or not subject.is_active:
        raise NotFoundError("Subject not found or inactive.")
    return subject


def create_subject(db: Session, data: SubjectCreate) -> Subject:
    """Create a subject with a unique name and code."""
    ensure_subject_is_unique(db, data.name, data.code)
    subject = Subject(name=data.name, code=data.code)
    db.add(subject)
    db.commit()
    return subject


def update_subject(db: Session, subject_id: int, data: SubjectUpdate) -> Subject:
    """Change the given fields of a subject."""
    subject = db.get(Subject, subject_id)
    if subject is None:
        raise NotFoundError("Subject not found.")
    ensure_subject_is_unique(
        db, data.name or subject.name, data.code or subject.code, ignore_subject_id=subject.id
    )
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(subject, field, value)
    db.commit()
    return subject


def ensure_subject_is_unique(
    db: Session, name: str, code: str, ignore_subject_id: int | None = None
) -> None:
    """Stop if another subject has the same name (in any letter case) or code."""
    query = select(Subject.id).where(
        or_(func.lower(Subject.name) == name.lower(), Subject.code == code)
    )
    if ignore_subject_id is not None:
        query = query.where(Subject.id != ignore_subject_id)
    if db.scalar(query.limit(1)) is not None:
        raise ConflictError("Another subject already uses this name or code.")
