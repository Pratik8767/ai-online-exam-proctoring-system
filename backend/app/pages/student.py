"""Student pages."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.core.dependencies import StudentUser
from app.core.templates import render_page

router = APIRouter(prefix="/student")


@router.get("/dashboard")
def dashboard(request: Request, user: StudentUser) -> HTMLResponse:
    return render_page(request, "student/dashboard.html", user=user)


@router.get("/progress")
def progress_page(request: Request, user: StudentUser) -> HTMLResponse:
    return render_page(request, "student/progress.html", user=user)


@router.get("/exams/{exam_id}/start")
def start_page(request: Request, exam_id: int, user: StudentUser) -> HTMLResponse:
    """Show instructions and consent. The API checks that the exam is assigned."""
    return render_page(request, "student/exam-start.html", user=user, exam_id=exam_id)


@router.get("/exams/{exam_id}/take")
def exam_page(request: Request, exam_id: int, user: StudentUser) -> HTMLResponse:
    return render_page(request, "student/exam-take.html", user=user, exam_id=exam_id)


@router.get("/results/{attempt_id}")
def result_page(request: Request, attempt_id: int, user: StudentUser) -> HTMLResponse:
    return render_page(request, "student/result.html", user=user, attempt_id=attempt_id)
