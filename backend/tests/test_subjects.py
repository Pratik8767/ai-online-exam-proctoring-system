"""Subject management tests."""

from app.models import UserRole
from conftest import LoginAs


def test_admin_adds_and_edits_subject(login_as: LoginAs) -> None:
    admin = login_as(UserRole.ADMIN)

    created = admin.post("/api/subjects", json={"name": " Networks ", "code": "cn"})

    assert created.status_code == 201
    subject = created.json()
    assert (subject["name"], subject["code"]) == ("Networks", "CN")
    path = f"/api/subjects/{subject['id']}"
    changed = admin.patch(path, json={"name": "Computer Networks"})
    assert changed.json()["name"] == "Computer Networks"
    assert changed.json()["code"] == "CN"


def test_duplicate_subject_is_rejected(login_as: LoginAs) -> None:
    admin = login_as(UserRole.ADMIN)
    admin.post("/api/subjects", json={"name": "Networks", "code": "CN"})
    other = admin.post("/api/subjects", json={"name": "Python", "code": "PY"}).json()

    assert admin.post("/api/subjects", json={"name": "NETWORKS", "code": "X"}).status_code == 409
    assert admin.post("/api/subjects", json={"name": "Other", "code": "cn"}).status_code == 409
    assert admin.patch(f"/api/subjects/{other['id']}", json={"code": "CN"}).status_code == 409


def test_blank_and_unknown_subject(login_as: LoginAs) -> None:
    admin = login_as(UserRole.ADMIN)
    assert admin.post("/api/subjects", json={"name": " ", "code": "A"}).status_code == 422
    assert admin.patch("/api/subjects/999", json={"name": "A"}).status_code == 404


def test_teacher_sees_only_active_subjects(login_as: LoginAs) -> None:
    admin, teacher = login_as(UserRole.ADMIN), login_as(UserRole.TEACHER)
    subject = admin.post("/api/subjects", json={"name": "Networks", "code": "CN"}).json()
    assert len(teacher.get("/api/subjects").json()) == 1

    admin.patch(f"/api/subjects/{subject['id']}", json={"is_active": False})

    assert teacher.get("/api/subjects").json() == []
    assert len(admin.get("/api/subjects").json()) == 1
