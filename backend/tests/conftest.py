"""Shared test setup. Tests use a temporary database, never the real one."""

import os
import tempfile
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

# These must be set before the application is imported.
TEST_FOLDER = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(TEST_FOLDER.name) / 'test.db').as_posix()}"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"
os.environ["BCRYPT_ROUNDS"] = "4"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from httpx import Response  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import Base, SessionLocal, create_tables, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Subject, User, UserRole  # noqa: E402
from app.schemas.subject import SubjectCreate  # noqa: E402
from app.schemas.user import UserCreate  # noqa: E402
from app.services import subject_service, user_service  # noqa: E402

PASSWORD = "Password@123"
LoginAs = Callable[[UserRole], TestClient]


def login(client: TestClient, email: str, password: str) -> Response:
    """Send a login request."""
    return client.post("/api/auth/login", json={"email": email, "password": password})


@pytest.fixture(autouse=True)
def clean_database() -> Iterator[None]:
    """Give every test empty tables."""
    create_tables()
    yield
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


@pytest.fixture
def users(db: Session) -> dict[UserRole, User]:
    """Create one user per role."""
    return {
        role: user_service.create_user(
            db,
            UserCreate(
                full_name=f"Test {role}",
                email=f"{role}@example.com",
                password=PASSWORD,
                role=role,
            ),
        )
        for role in UserRole
    }


@pytest.fixture
def client() -> TestClient:
    """A visitor who is not logged in."""
    return TestClient(app, follow_redirects=False)


@pytest.fixture
def login_as(users: dict[UserRole, User]) -> LoginAs:
    """Return a function that gives a logged-in client for a role."""

    def create_client(role: UserRole) -> TestClient:
        role_client = TestClient(app, follow_redirects=False)
        assert login(role_client, users[role].email, PASSWORD).status_code == 200
        return role_client

    return create_client


@pytest.fixture
def subject(db: Session) -> Subject:
    return subject_service.create_subject(db, SubjectCreate(name="Networks", code="CN"))


@pytest.fixture
def other_teacher(users: dict[UserRole, User], db: Session) -> TestClient:
    """A second teacher, for ownership checks."""
    data = UserCreate(
        full_name="Other", email="other@example.com", password=PASSWORD, role=UserRole.TEACHER
    )
    user_service.create_user(db, data)
    client = TestClient(app, follow_redirects=False)
    assert login(client, data.email, PASSWORD).status_code == 200
    return client


def make_question(subject_id: int, **changes: Any) -> dict[str, Any]:
    """Return valid input for a single-choice question."""
    question = {
        "subject_id": subject_id,
        "topic": "Basics",
        "difficulty": "easy",
        "type": "single_choice",
        "text": "How many layers does the OSI model have?",
        "options": [{"text": "7", "is_correct": True}, {"text": "5"}],
    }
    return question | changes
