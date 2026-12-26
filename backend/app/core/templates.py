"""Renders HTML pages from the frontend folder."""

from typing import Any

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.core.config import FRONTEND_DIR, settings

templates = Jinja2Templates(directory=FRONTEND_DIR / "templates")
templates.env.globals["app_name"] = settings.app_name


def render_page(
    request: Request, template: str, status_code: int = 200, **context: Any
) -> HTMLResponse:
    """Render a page that the browser must not keep, so Back after logout shows nothing."""
    response = templates.TemplateResponse(request, template, context, status_code=status_code)
    response.headers["Cache-Control"] = "no-store"
    return response
