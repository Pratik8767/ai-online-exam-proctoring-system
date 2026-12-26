"""Student pages."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.core.dependencies import StudentUser
from app.core.templates import render_page

router = APIRouter(prefix="/student")


@router.get("/dashboard")
def dashboard(request: Request, user: StudentUser) -> HTMLResponse:
    return render_page(request, "student/dashboard.html", user=user)
