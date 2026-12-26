"""Rules for managing user accounts."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InvalidRequestError, NotFoundError
from app.core.security import hash_password
from app.models import User, UserRole
from app.schemas.user import UserCreate, UserSummary, UserUpdate


def list_users(db: Session, role: UserRole | None = None, search: str = "") -> list[User]:
    """Return users in name order, filtered by role and by name or email."""
    query = select(User).order_by(User.full_name, User.id)
    if role:
        query = query.where(User.role == role)
    if search.strip():
        term = search.strip()
        query = query.where(
            or_(
                User.full_name.icontains(term, autoescape=True),
                User.email.icontains(term, autoescape=True),
            )
        )
    return list(db.scalars(query))


def list_active_students(db: Session) -> list[User]:
    """Return the students who can be assigned to an exam."""
    query = (
        select(User)
        .where(User.role == UserRole.STUDENT, User.is_active.is_(True))
        .order_by(User.full_name, User.id)
    )
    return list(db.scalars(query))


def count_active_users(db: Session) -> UserSummary:
    """Count active accounts per role."""
    query = select(User.role, func.count()).where(User.is_active.is_(True)).group_by(User.role)
    counts = {role: count for role, count in db.execute(query)}
    return UserSummary(
        admins=counts.get(UserRole.ADMIN, 0),
        teachers=counts.get(UserRole.TEACHER, 0),
        students=counts.get(UserRole.STUDENT, 0),
    )


def create_user(db: Session, data: UserCreate) -> User:
    """Create an account with a unique email."""
    ensure_email_is_free(db, data.email)
    user = User(
        full_name=data.full_name,
        email=data.email,
        password_hash=hash_password(data.password),
        role=data.role,
    )
    db.add(user)
    db.commit()
    return user


def update_user(db: Session, user_id: int, data: UserUpdate, current_admin: User) -> User:
    """Change the given fields of an account."""
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    if user.id == current_admin.id and data.is_active is False:
        raise InvalidRequestError("You cannot deactivate your own account.")

    changes = data.model_dump(exclude_none=True)
    if "email" in changes:
        ensure_email_is_free(db, changes["email"], ignore_user_id=user.id)
    if "password" in changes:
        user.password_hash = hash_password(changes.pop("password"))
    for field, value in changes.items():
        setattr(user, field, value)
    db.commit()
    return user


def ensure_email_is_free(db: Session, email: str, ignore_user_id: int | None = None) -> None:
    """Stop if another account already uses the email."""
    owner_id = db.scalar(select(User.id).where(User.email == email))
    if owner_id is not None and owner_id != ignore_user_id:
        raise ConflictError("Another account already uses this email.")
