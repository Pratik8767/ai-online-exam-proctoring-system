"""The public content of a certificate."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class CertificateDetails(BaseModel):
    """Printed on the certificate and shown on the verification page."""

    code: str
    student_name: str
    exam_title: str
    subject_name: str
    percentage: Decimal
    exam_date: datetime
    issued_at: datetime
