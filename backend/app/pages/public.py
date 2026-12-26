"""Pages that open without a login."""

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, Response

from app.core.dependencies import OptionalUser
from app.core.templates import render_page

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
