"""Admin pages."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.core.dependencies import AdminUser
from app.core.templates import render_page

router = APIRouter(prefix="/admin")


@router.get("/dashboard")
def dashboard(request: Request, user: AdminUser) -> HTMLResponse:
    return render_page(request, "admin/dashboard.html", user=user)


@router.get("/users")
def users_page(request: Request, user: AdminUser) -> HTMLResponse:
    return render_page(request, "admin/users.html", user=user)


@router.get("/reports")
def reports_page(request: Request, user: AdminUser) -> HTMLResponse:
    return render_page(request, "admin/reports.html", user=user)


@router.get("/subjects")
def subjects_page(request: Request, user: AdminUser) -> HTMLResponse:
    return render_page(request, "admin/subjects.html", user=user)
