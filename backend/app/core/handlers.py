"""Turns errors into JSON for the API and into HTML for pages."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse, Response
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException

from app.core.errors import AppError, NotLoggedInError
from app.core.templates import render_page


def error_response(request: Request, status_code: int, message: str) -> Response:
    """Return the error in the format the caller expects."""
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": message}, status_code=status_code)
    return render_page(
        request, "error.html", status_code=status_code, code=status_code, message=message
    )


def handle_app_error(request: Request, error: AppError) -> Response:
    is_page = not request.url.path.startswith("/api/")
    if is_page and isinstance(error, NotLoggedInError):
        return RedirectResponse("/login", status_code=303)
    return error_response(request, error.status_code, error.message)


def handle_http_error(request: Request, error: HTTPException) -> Response:
    message = "Page not found." if error.status_code == 404 else str(error.detail)
    return error_response(request, error.status_code, message)


def handle_validation_error(request: Request, error: RequestValidationError) -> Response:
    """Name the wrong fields without repeating the input, which may hold a password."""
    messages = []
    for item in error.errors():
        field = str(item["loc"][-1]).replace("_", " ").capitalize()
        reason = item["msg"].removeprefix("Value error, ")
        messages.append(f"{field}: {reason}")
    return error_response(request, 422, "; ".join(messages))


def handle_integrity_error(request: Request, _error: IntegrityError) -> Response:
    """Cover the rare case where two requests save the same unique value together."""
    return error_response(request, 409, "This change conflicts with existing data.")


def register_error_handlers(app: FastAPI) -> None:
    """Connect all handlers to the application."""
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(HTTPException, handle_http_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(IntegrityError, handle_integrity_error)
