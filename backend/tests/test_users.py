"""User management tests."""

from typing import Any

import pytest

from app.models import User, UserRole
from conftest import PASSWORD, LoginAs, login

NEW_USER = {
    "full_name": "  Asha Rao ",
    "email": "Asha@Example.com",
    "password": "Welcome@123",
    "role": "student",
}


def test_admin_creates_user_who_can_log_in(login_as: LoginAs) -> None:
    admin = login_as(UserRole.ADMIN)

    response = admin.post("/api/users", json=NEW_USER)

    assert response.status_code == 201
    assert response.json()["full_name"] == "Asha Rao"
    assert response.json()["email"] == "asha@example.com"
    assert login(admin, "asha@example.com", "Welcome@123").status_code == 200


@pytest.mark.parametrize(
    "change",
    [
        {"full_name": "   "},
        {"email": "wrong"},
        {"password": "short"},
        {"password": "é" * 40},
        {"role": "owner"},
    ],
)
def test_invalid_user_is_rejected(login_as: LoginAs, change: dict[str, Any]) -> None:
    response = login_as(UserRole.ADMIN).post("/api/users", json=NEW_USER | change)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_duplicate_email_is_rejected(login_as: LoginAs, users: dict[UserRole, User]) -> None:
    admin = login_as(UserRole.ADMIN)
    taken = {"email": "TEACHER@example.com"}

    assert admin.post("/api/users", json=NEW_USER | taken).status_code == 409
    student_id = users[UserRole.STUDENT].id
    assert admin.patch(f"/api/users/{student_id}", json=taken).status_code == 409


def test_edit_changes_only_given_fields(login_as: LoginAs, users: dict[UserRole, User]) -> None:
    admin = login_as(UserRole.ADMIN)
    path = f"/api/users/{users[UserRole.STUDENT].id}"

    changed = admin.patch(path, json={"full_name": "New Name", "role": "admin"}).json()

    assert changed["full_name"] == "New Name"
    assert changed["email"] == "student@example.com"
    assert changed["role"] == "student"
    assert login(admin, "student@example.com", PASSWORD).status_code == 200


def test_password_reset(login_as: LoginAs, users: dict[UserRole, User]) -> None:
    admin = login_as(UserRole.ADMIN)
    path = f"/api/users/{users[UserRole.STUDENT].id}"

    assert admin.patch(path, json={"password": "Changed@123"}).status_code == 200

    assert login(admin, "student@example.com", PASSWORD).status_code == 401
    assert login(admin, "student@example.com", "Changed@123").status_code == 200


def test_admin_cannot_deactivate_self(login_as: LoginAs, users: dict[UserRole, User]) -> None:
    path = f"/api/users/{users[UserRole.ADMIN].id}"
    response = login_as(UserRole.ADMIN).patch(path, json={"is_active": False})
    assert response.status_code == 400


def test_unknown_user(login_as: LoginAs) -> None:
    assert login_as(UserRole.ADMIN).patch("/api/users/999", json={}).status_code == 404


def test_filter_and_summary(login_as: LoginAs) -> None:
    admin = login_as(UserRole.ADMIN)
    admin.post("/api/users", json=NEW_USER)

    assert len(admin.get("/api/users").json()) == 4
    assert len(admin.get("/api/users", params={"role": "student"}).json()) == 2
    assert len(admin.get("/api/users", params={"search": "ASHA"}).json()) == 1
    assert admin.get("/api/users", params={"search": "%"}).json() == []
    assert admin.get("/api/users/summary").json() == {"admins": 1, "teachers": 1, "students": 2}
