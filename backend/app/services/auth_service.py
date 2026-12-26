"""Login rules."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotLoggedInError
from app.core.security import hash_password, verify_password
from app.models import User

# Checked when the email is unknown, so both failures take the same time.
UNKNOWN_USER_HASH = hash_password("unknown-user")


def authenticate(db: Session, email: str, password: str) -> User:
    """Return the user if the login details are correct."""
    user = db.scalar(select(User).where(User.email == email))
    password_hash = user.password_hash if user else UNKNOWN_USER_HASH
    is_correct = verify_password(password, password_hash)
    if user is None or not is_correct:
        raise NotLoggedInError("Incorrect email or password.")
    if not user.is_active:
        raise NotLoggedInError("This account is deactivated. Contact the administrator.")
    return user
