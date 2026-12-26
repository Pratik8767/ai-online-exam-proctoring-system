"""Teacher pages."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.core.dependencies import TeacherUser
from app.core.templates import render_page

router = APIRouter(prefix="/teacher")


@router.get("/dashboard")
def dashboard(request: Request, user: TeacherUser) -> HTMLResponse:
    return render_page(request, "teacher/dashboard.html", user=user)
