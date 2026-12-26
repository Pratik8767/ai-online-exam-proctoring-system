"""Request and response shapes for login and user accounts."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models import UserRole
from app.schemas.common import Email, Name, NewPassword


class LoginRequest(BaseModel):
    email: Email
    password: str


class UserCreate(BaseModel):
    full_name: Name
    email: Email
    password: NewPassword
    role: UserRole


class UserUpdate(BaseModel):
    """Only the fields that are sent are changed. The role is fixed after creation."""

    full_name: Name | None = None
    email: Email | None = None
    password: NewPassword | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime


class UserSummary(BaseModel):
    """Number of active accounts per role."""

    admins: int
    teachers: int
    students: int
