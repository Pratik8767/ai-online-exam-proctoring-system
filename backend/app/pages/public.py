"""Pages that open without a login."""

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, Response

from app.core.dependencies import DbSession, OptionalUser
from app.core.templates import render_page
from app.services import certificate_service

router = APIRouter()


@router.get("/")
def home(user: OptionalUser) -> RedirectResponse:
    """Send the visitor to their dashboard or to the login page."""
    return RedirectResponse(f"/{user.role}/dashboard" if user else "/login", status_code=303)


@router.get("/login")
def login_page(request: Request, user: OptionalUser) -> Response:
    if user:
        return RedirectResponse("/", status_code=303)
    return render_page(request, "auth/login.html")


@router.get("/verify")
def verify_form(request: Request, code: str = "") -> Response:
    """Show the form for typing a certificate code, for phones that cannot scan it."""
    if code.strip():
        clean_code = certificate_service.clean_code(code)
        return RedirectResponse(f"/verify/{clean_code or 'unknown'}", status_code=303)
    return render_page(request, "public/verify.html", code=None, certificate=None)


@router.get("/verify/{code}")
def verify_certificate(request: Request, code: str, db: DbSession) -> Response:
    """Show whether a certificate is genuine. The QR code opens this page."""
    certificate = certificate_service.find_certificate(db, code)
    return render_page(
        request,
        "public/verify.html",
        status_code=200 if certificate else 404,
        code=code,
        certificate=certificate,
    )
