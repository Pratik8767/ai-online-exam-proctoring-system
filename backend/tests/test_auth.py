"""Login, logout and token tests."""

from datetime import timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.database import utc_now
from app.core.security import create_token
from app.models import User, UserRole
from conftest import PASSWORD, LoginAs, login

Users = dict[UserRole, User]


def test_login_sets_safe_cookie_and_hides_password(client: TestClient, users: Users) -> None:
    response = login(client, "student@example.com", PASSWORD)

    assert response.status_code == 200
    assert response.json()["role"] == "student"
    assert "password" not in response.text
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie


def test_email_is_not_case_sensitive(client: TestClient, users: Users) -> None:
    assert login(client, "STUDENT@Example.com", PASSWORD).status_code == 200


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("student@example.com", "wrong-password"),
        ("nobody@example.com", PASSWORD),
        ("student@example.com", "x" * 100),
    ],
)
def test_wrong_details_give_the_same_error(
    client: TestClient, users: Users, email: str, password: str
) -> None:
    response = login(client, email, password)

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password."


def test_validation_error_does_not_repeat_password(client: TestClient) -> None:
    response = login(client, "not-an-email", "my-secret-password")

    assert response.status_code == 422
    assert "my-secret-password" not in response.text


def test_logout_ends_session(login_as: LoginAs) -> None:
    student = login_as(UserRole.STUDENT)
    assert student.get("/api/auth/me").status_code == 200

    assert student.post("/api/auth/logout").status_code == 204

    assert student.get("/api/auth/me").status_code == 401


def test_deactivated_user_is_blocked_with_old_cookie(login_as: LoginAs, users: Users) -> None:
    student, admin = login_as(UserRole.STUDENT), login_as(UserRole.ADMIN)
    student_id = users[UserRole.STUDENT].id

    response = admin.patch(f"/api/users/{student_id}", json={"is_active": False})

    assert response.status_code == 200
    assert student.get("/api/auth/me").status_code == 401
    assert student.get("/student/dashboard").headers["location"] == "/login"
    assert login(student, "student@example.com", PASSWORD).status_code == 401


def test_invalid_tokens_are_rejected(client: TestClient, users: Users) -> None:
    user_id = str(users[UserRole.ADMIN].id)
    expired = {"sub": user_id, "exp": utc_now() - timedelta(minutes=1)}
    valid = {"sub": user_id, "exp": utc_now() + timedelta(hours=1)}
    bad_tokens = [
        "not-a-token",
        jwt.encode(expired, settings.secret_key, algorithm="HS256"),
        jwt.encode(valid, "a-different-secret-key-of-enough-length", algorithm="HS256"),
        jwt.encode(valid, None, algorithm="none"),
        create_token(user_id=99999),
    ]
    for token in bad_tokens:
        client.cookies.set("access_token", token)
        assert client.get("/api/auth/me").status_code == 401
