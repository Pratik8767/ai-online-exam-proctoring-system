"""Application errors. Services raise them and handlers.py turns them into responses."""

from collections.abc import Iterable, Mapping
from typing import Any


class AppError(Exception):
    """Base class for errors with a message that is safe to show to the user."""

    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidRequestError(AppError):
    """The request breaks a business rule."""


class NotLoggedInError(AppError):
    """The user must log in first."""

    status_code = 401


class AccessDeniedError(AppError):
    """The user is logged in but does not have permission."""

    status_code = 403


class NotFoundError(AppError):
    """The requested record does not exist."""

    status_code = 404


class ConflictError(AppError):
    """The change clashes with existing data."""

    status_code = 409


def describe_validation_errors(errors: Iterable[Mapping[str, Any]]) -> str:
    """Name the wrong fields without repeating the input, which may hold a password."""
    messages = []
    for error in errors:
        reason = error["msg"].removeprefix("Value error, ")
        fields = [part for part in error["loc"] if isinstance(part, str) and part != "body"]
        if fields:
            reason = f"{fields[-1].replace('_', ' ').capitalize()}: {reason}"
        messages.append(reason)
    return "; ".join(messages)
