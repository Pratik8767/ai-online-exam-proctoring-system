"""Application errors. Services raise them and handlers.py turns them into responses."""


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
