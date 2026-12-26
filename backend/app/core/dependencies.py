"""Shared request dependencies: database session, current user and role checks."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Cookie, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AccessDeniedError, NotLoggedInError
from app.core.security import read_token
from app.models import User, UserRole

LOGIN_COOKIE = "access_token"

DbSession = Annotated[Session, Depends(get_db)]
LoginCookie = Annotated[str | None, Cookie(alias=LOGIN_COOKIE)]


def get_optional_user(db: DbSession, token: LoginCookie = None) -> User | None:
    """Return the logged-in user, or None. A deactivated user counts as logged out."""
    user_id = read_token(token) if token else None
    user = db.get(User, user_id) if user_id is not None else None
    return user if user and user.is_active else None


def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    """Return the logged-in user or stop the request."""
    if user is None:
        raise NotLoggedInError("Please log in to continue.")
    return user


def require_role(*allowed_roles: UserRole) -> Callable[[User], User]:
    """Create a dependency that allows only the given roles."""

    def check_role(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role not in allowed_roles:
            raise AccessDeniedError("You do not have permission to do this.")
        return user

    return check_role


OptionalUser = Annotated[User | None, Depends(get_optional_user)]
CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
TeacherUser = Annotated[User, Depends(require_role(UserRole.TEACHER))]
StudentUser = Annotated[User, Depends(require_role(UserRole.STUDENT))]
StaffUser = Annotated[User, Depends(require_role(UserRole.ADMIN, UserRole.TEACHER))]
