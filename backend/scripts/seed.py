"""Adds demo accounts and subjects.

Run from the project root:
    python backend/scripts/seed.py            Add missing demo data
    python backend/scripts/seed.py --reset    Delete ALL data first, then add demo data
"""

import argparse
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

# Lets this script find the "app" package when it is run directly.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import Base, SessionLocal, create_tables, engine  # noqa: E402
from app.models import Subject, User, UserRole  # noqa: E402
from app.schemas.subject import SubjectCreate  # noqa: E402
from app.schemas.user import UserCreate  # noqa: E402
from app.services import subject_service, user_service  # noqa: E402

DEMO_USERS = [
    ("Demo Admin", "admin@example.com", "Admin@123", UserRole.ADMIN),
    ("Demo Teacher", "teacher@example.com", "Teacher@123", UserRole.TEACHER),
    ("Demo Student", "student@example.com", "Student@123", UserRole.STUDENT),
]
DEMO_SUBJECTS = [
    ("Database Management Systems", "DBMS"),
    ("Operating Systems", "OS"),
    ("Python Programming", "PY"),
]


def add_demo_data(db: Session) -> None:
    """Add each demo record that does not exist yet."""
    for full_name, email, password, role in DEMO_USERS:
        if db.scalar(select(User.id).where(User.email == email)) is None:
            data = UserCreate(full_name=full_name, email=email, password=password, role=role)
            user_service.create_user(db, data)
    for name, code in DEMO_SUBJECTS:
        if db.scalar(select(Subject.id).where(Subject.code == code)) is None:
            subject_service.create_subject(db, SubjectCreate(name=name, code=code))


def main() -> None:
    parser = argparse.ArgumentParser(description="Add demo data")
    parser.add_argument("--reset", action="store_true", help="delete ALL existing data first")
    arguments = parser.parse_args()

    create_tables()
    if arguments.reset:
        Base.metadata.drop_all(engine)
        create_tables()
    with SessionLocal() as db:
        add_demo_data(db)

    print("Demo accounts:")
    for _name, email, password, role in DEMO_USERS:
        print(f"  {role:<8} {email:<22} {password}")


if __name__ == "__main__":
    main()
