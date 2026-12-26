"""Field types shared by several schemas."""

from typing import Annotated

from pydantic import AfterValidator, EmailStr, StringConstraints

from app.core.security import MAX_PASSWORD_BYTES

MIN_PASSWORD_LENGTH = 8


def check_password(password: str) -> str:
    """Apply the password length rules."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"must have at least {MIN_PASSWORD_LENGTH} characters")
    if len(password.encode()) > MAX_PASSWORD_BYTES:
        raise ValueError("is too long")
    return password


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
SubjectCode = Annotated[
    str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=1, max_length=20)
]
# Lower case, so the same address cannot be registered twice.
Email = Annotated[EmailStr, AfterValidator(str.lower)]
NewPassword = Annotated[str, AfterValidator(check_password)]
