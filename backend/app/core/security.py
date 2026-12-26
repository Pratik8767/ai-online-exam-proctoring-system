"""Password hashing and login tokens."""

from datetime import timedelta

import bcrypt
import jwt

from app.core.config import settings
from app.core.database import utc_now

TOKEN_ALGORITHM = "HS256"
# bcrypt cannot process passwords longer than this.
MAX_PASSWORD_BYTES = 72


def hash_password(password: str) -> str:
    """Return a salted bcrypt hash of the password."""
    salt = bcrypt.gensalt(rounds=settings.bcrypt_rounds)
    return bcrypt.hashpw(password.encode(), salt).decode()


def verify_password(password: str, password_hash: str) -> bool:
    """Check a password against its stored hash."""
    password_bytes = password.encode()
    if len(password_bytes) > MAX_PASSWORD_BYTES:
        return False
    return bcrypt.checkpw(password_bytes, password_hash.encode())


def create_token(user_id: int) -> str:
    """Create a signed token that identifies the user until it expires."""
    expires_at = utc_now() + timedelta(hours=settings.login_hours)
    payload = {"sub": str(user_id), "exp": expires_at}
    return jwt.encode(payload, settings.secret_key, algorithm=TOKEN_ALGORITHM)


def read_token(token: str) -> int | None:
    """Return the user id from a valid token, or None if it is invalid or expired."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[TOKEN_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        return int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
