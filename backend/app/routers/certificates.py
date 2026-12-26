"""Certificate download, for students only. Verification is a public page."""

from fastapi import APIRouter, Request, Response

from app.core.dependencies import DbSession, StudentUser
from app.core.network import get_public_url
from app.services import certificate_pdf_service, certificate_service

router = APIRouter(prefix="/api/certificates", tags=["Certificates"])


@router.get("/{attempt_id}")
def download_certificate(
    attempt_id: int, request: Request, student: StudentUser, db: DbSession
) -> Response:
    certificate = certificate_service.get_certificate(db, attempt_id, student)
    verify_url = f"{get_public_url(str(request.base_url))}/verify/{certificate.code}"
    content = certificate_pdf_service.create_certificate_pdf(certificate, verify_url)
    headers = {"Content-Disposition": f'attachment; filename="certificate-{certificate.code}.pdf"'}
    return Response(content, media_type="application/pdf", headers=headers)
