"""Login and logout API."""

from fastapi import APIRouter, Response

from app.core.config import settings
from app.core.dependencies import LOGIN_COOKIE, CurrentUser, DbSession
from app.core.security import create_token
from app.models import User
from app.schemas.user import LoginRequest, UserResponse
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=UserResponse)
def login(data: LoginRequest, response: Response, db: DbSession) -> User:
    """Check the login details and set the login cookie."""
    user = auth_service.authenticate(db, data.email, data.password)
    response.set_cookie(
        LOGIN_COOKIE,
        create_token(user.id),
        max_age=settings.login_hours * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return user


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    """Remove the login cookie."""
    response.delete_cookie(LOGIN_COOKIE)


@router.get("/me", response_model=UserResponse)
def get_me(user: CurrentUser) -> User:
    """Return the logged-in user."""
    return user
