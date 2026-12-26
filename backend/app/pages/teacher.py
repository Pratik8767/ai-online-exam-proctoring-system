"""Teacher pages."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.core.dependencies import TeacherUser
from app.core.templates import render_page

router = APIRouter(prefix="/teacher")


@router.get("/dashboard")
def dashboard(request: Request, user: TeacherUser) -> HTMLResponse:
    return render_page(request, "teacher/dashboard.html", user=user)


@router.get("/questions")
def questions_page(request: Request, user: TeacherUser) -> HTMLResponse:
    return render_page(request, "teacher/questions.html", user=user)


@router.get("/exams")
def exams_page(request: Request, user: TeacherUser) -> HTMLResponse:
    return render_page(request, "teacher/exams.html", user=user)


@router.get("/exams/{exam_id}")
def exam_page(request: Request, exam_id: int, user: TeacherUser) -> HTMLResponse:
    """Show the exam editor. The API checks that the exam belongs to the teacher."""
    return render_page(request, "teacher/exam-detail.html", user=user, exam_id=exam_id)


@router.get("/exams/{exam_id}/results")
def results_page(request: Request, exam_id: int, user: TeacherUser) -> HTMLResponse:
    return render_page(request, "teacher/exam-results.html", user=user, exam_id=exam_id)


@router.get("/exams/{exam_id}/analytics")
def analytics_page(request: Request, exam_id: int, user: TeacherUser) -> HTMLResponse:
    return render_page(request, "teacher/exam-analytics.html", user=user, exam_id=exam_id)


@router.get("/exams/{exam_id}/monitor")
def monitor_page(request: Request, exam_id: int, user: TeacherUser) -> HTMLResponse:
    return render_page(request, "teacher/exam-monitor.html", user=user, exam_id=exam_id)


@router.get("/attempts/{attempt_id}")
def review_page(request: Request, attempt_id: int, user: TeacherUser) -> HTMLResponse:
    return render_page(request, "teacher/attempt-review.html", user=user, attempt_id=attempt_id)
