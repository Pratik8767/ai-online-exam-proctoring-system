"""Rules for issuing and verifying certificates."""

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.models import Attempt, Certificate, Result, User
from app.schemas.certificate import CertificateDetails
from app.services.attempt_service import get_own_attempt
from app.services.result_service import get_student_result

# Letters and digits that are easy to confuse, such as O and 0, are left out.
CODE_CHARACTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 12
GROUP_LENGTH = 4


def get_certificate(db: Session, attempt_id: int, student: User) -> CertificateDetails:
    """Return the student's certificate. It is issued at the first download."""
    # This also checks that the attempt is the student's own and that the result is published.
    result = get_student_result(db, attempt_id, student)
    if not result.is_passed:
        raise ConflictError("A certificate is given only for a passed exam.")
    attempt = get_own_attempt(db, attempt_id, student)
    certificate = db.scalar(
        select(Certificate).where(Certificate.result_id == attempt.result.id)
    )
    if certificate is None:
        certificate = Certificate(result_id=attempt.result.id, code=create_code())
        db.add(certificate)
        db.commit()
    return to_details(certificate, attempt)


def find_certificate(db: Session, code: str) -> CertificateDetails | None:
    """Return the certificate with this code, or None if it does not exist."""
    query = (
        select(Certificate, Attempt)
        .join(Result, Result.id == Certificate.result_id)
        .join(Attempt, Attempt.id == Result.attempt_id)
        .where(Certificate.code == clean_code(code))
    )
    row = db.execute(query).first()
    return to_details(row[0], row[1]) if row else None


def create_code() -> str:
    """Create a random code that cannot be guessed, such as ABCD-EFGH-2345."""
    return group_code("".join(secrets.choice(CODE_CHARACTERS) for _ in range(CODE_LENGTH)))


def clean_code(code: str) -> str:
    """Accept a typed code with small letters, spaces or missing dashes."""
    characters = [character for character in code.upper() if character in CODE_CHARACTERS]
    return group_code("".join(characters[: CODE_LENGTH + 1]))


def group_code(characters: str) -> str:
    groups = range(0, len(characters), GROUP_LENGTH)
    return "-".join(characters[start : start + GROUP_LENGTH] for start in groups)


def to_details(certificate: Certificate, attempt: Attempt) -> CertificateDetails:
    return CertificateDetails(
        code=certificate.code,
        student_name=attempt.student.full_name,
        exam_title=attempt.exam.title,
        subject_name=attempt.exam.subject.name,
        percentage=attempt.result.percentage,
        exam_date=attempt.submitted_at,
        issued_at=certificate.issued_at,
    )
