"""User account API, for admins only."""

from fastapi import APIRouter

from app.core.dependencies import AdminUser, DbSession
from app.models import User, UserRole
from app.schemas.user import UserCreate, UserResponse, UserSummary, UserUpdate
from app.services import user_service

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("", response_model=list[UserResponse])
def list_users(
    _admin: AdminUser, db: DbSession, role: UserRole | None = None, search: str = ""
) -> list[User]:
    return user_service.list_users(db, role, search)


@router.get("/summary")
def get_summary(_admin: AdminUser, db: DbSession) -> UserSummary:
    return user_service.count_active_users(db)


@router.post("", response_model=UserResponse, status_code=201)
def create_user(data: UserCreate, _admin: AdminUser, db: DbSession) -> User:
    return user_service.create_user(db, data)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, data: UserUpdate, admin: AdminUser, db: DbSession) -> User:
    return user_service.update_user(db, user_id, data, admin)
