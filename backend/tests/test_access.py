"""Role checks on every page and API."""

import re

import pytest
from fastapi.testclient import TestClient

from app.main import PAGE_MODULES, ROUTER_MODULES
from app.models import UserRole
from conftest import LoginAs

ADMIN, TEACHER, STUDENT = UserRole.ADMIN, UserRole.TEACHER, UserRole.STUDENT

PAGES = [
    ("/admin/dashboard", {ADMIN}),
    ("/admin/users", {ADMIN}),
    ("/admin/subjects", {ADMIN}),
    ("/teacher/dashboard", {TEACHER}),
    ("/teacher/questions", {TEACHER}),
    ("/teacher/exams", {TEACHER}),
    ("/teacher/exams/1", {TEACHER}),
    ("/teacher/exams/1/results", {TEACHER}),
    ("/admin/reports", {ADMIN}),
    ("/teacher/exams/1/monitor", {TEACHER}),
    ("/teacher/exams/1/analytics", {TEACHER}),
    ("/student/progress", {STUDENT}),
    ("/teacher/attempts/1", {TEACHER}),
    ("/student/dashboard", {STUDENT}),
    ("/student/exams/1/start", {STUDENT}),
    ("/student/exams/1/take", {STUDENT}),
    ("/student/results/1", {STUDENT}),
]
APIS = [
    ("GET", "/api/users", {ADMIN}),
    ("GET", "/api/users/summary", {ADMIN}),
    ("POST", "/api/users", {ADMIN}),
    ("PATCH", "/api/users/1", {ADMIN}),
    ("GET", "/api/subjects", {ADMIN, TEACHER}),
    ("POST", "/api/subjects", {ADMIN}),
    ("PATCH", "/api/subjects/1", {ADMIN}),
    ("GET", "/api/questions", {TEACHER}),
    ("POST", "/api/questions", {TEACHER}),
    ("PUT", "/api/questions/1", {TEACHER}),
    ("DELETE", "/api/questions/1", {TEACHER}),
    ("GET", "/api/questions/import-template", {TEACHER}),
    ("POST", "/api/questions/import", {TEACHER}),
    ("GET", "/api/exams", {TEACHER}),
    ("POST", "/api/exams", {TEACHER}),
    ("GET", "/api/exams/assigned", {STUDENT}),
    ("GET", "/api/exams/student-choices", {TEACHER}),
    ("GET", "/api/exams/1", {TEACHER}),
    ("PUT", "/api/exams/1", {TEACHER}),
    ("DELETE", "/api/exams/1", {TEACHER}),
    ("PUT", "/api/exams/1/questions", {TEACHER}),
    ("PUT", "/api/exams/1/students", {TEACHER}),
    ("POST", "/api/exams/1/publish", {TEACHER}),
    ("POST", "/api/exams/1/unpublish", {TEACHER}),
    ("POST", "/api/attempts", {STUDENT}),
    ("POST", "/api/attempts/resume", {STUDENT}),
    ("POST", "/api/attempts/1/heartbeat", {STUDENT}),
    ("POST", "/api/attempts/1/violations", {STUDENT}),
    ("PUT", "/api/attempts/1/answers/1", {STUDENT}),
    ("POST", "/api/attempts/1/submit", {STUDENT}),
    ("GET", "/api/reviews/attempts/1", {TEACHER}),
    ("PUT", "/api/reviews/attempts/1/questions/1", {TEACHER}),
    ("GET", "/api/reviews/attempts/1/proctoring", {TEACHER}),
    ("PUT", "/api/reviews/attempts/1/decision", {TEACHER}),
    ("GET", "/api/monitoring/exams/1", {TEACHER}),
    ("GET", "/api/results/exams/1", {TEACHER}),
    ("POST", "/api/results/exams/1/publish", {TEACHER}),
    ("GET", "/api/results/1", {STUDENT}),
    ("GET", "/api/certificates/1", {STUDENT}),
    ("GET", "/api/analytics/me", {STUDENT}),
    ("GET", "/api/analytics/exams/1", {TEACHER}),
    ("GET", "/api/analytics/overview", {ADMIN}),
    ("GET", "/api/results/1/scorecard", {STUDENT}),
]
# Open to visitors, or to every role. Their own tests check them.
OTHER_ADDRESSES = {
    "/", "/login", "/verify", "/verify/{code}",
    "/api/auth/login", "/api/auth/logout", "/api/auth/me",
}  # fmt: skip


def test_every_address_has_a_role_check_test() -> None:
    """A new page or API cannot be forgotten in the lists above."""
    tested = [("GET", path) for path, _ in PAGES] + [(method, path) for method, path, _ in APIS]
    operations = [
        (method.upper(), path)
        for path, methods in find_addresses().items()
        for method in methods
        if path not in OTHER_ADDRESSES
    ]
    assert len(operations) == len(tested)
    for method, path in operations:
        pattern = re.sub(r"{\w+}", r"\\d+", path)
        assert any(method == m and re.fullmatch(pattern, p) for m, p in tested), (method, path)


def find_addresses() -> dict[str, set[str]]:
    """Return every page and API of the application with its methods."""
    addresses: dict[str, set[str]] = {}
    for module in (*ROUTER_MODULES, *PAGE_MODULES):
        for route in module.router.routes:
            addresses.setdefault(route.path, set()).update(route.methods)
    return addresses


@pytest.mark.parametrize("role", list(UserRole))
def test_each_role_lands_on_its_own_dashboard(login_as: LoginAs, role: UserRole) -> None:
    client = login_as(role)
    assert client.get("/").headers["location"] == f"/{role}/dashboard"
    assert client.get("/login").headers["location"] == "/"


@pytest.mark.parametrize("role", list(UserRole))
@pytest.mark.parametrize(("path", "allowed"), PAGES)
def test_page_access(
    login_as: LoginAs, role: UserRole, path: str, allowed: set[UserRole]
) -> None:
    response = login_as(role).get(path)

    assert response.status_code == (200 if role in allowed else 403)
    assert "text/html" in response.headers["content-type"]
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("role", list(UserRole))
@pytest.mark.parametrize(("method", "path", "allowed"), APIS)
def test_api_access(
    login_as: LoginAs, role: UserRole, method: str, path: str, allowed: set[UserRole]
) -> None:
    response = login_as(role).request(method, path)

    if role in allowed:
        assert response.status_code != 403
    else:
        assert response.status_code == 403


def test_visitor_is_blocked_everywhere(client: TestClient) -> None:
    assert client.get("/").headers["location"] == "/login"
    assert client.get("/login").status_code == 200
    for path, _allowed in PAGES:
        assert client.get(path).headers["location"] == "/login"
    for method, path, _allowed in APIS:
        assert client.request(method, path).status_code == 401


def test_unknown_address(client: TestClient) -> None:
    page, api = client.get("/unknown"), client.get("/api/unknown")
    assert page.status_code == api.status_code == 404
    assert "text/html" in page.headers["content-type"]
    assert "detail" in api.json()


@pytest.mark.parametrize(
    ("path", "file_type"),
    [
        ("js/common/api.js", "text/javascript"),
        ("vendor/mediapipe/vision_bundle.mjs", "text/javascript"),
        ("vendor/mediapipe/wasm/vision_wasm_internal.wasm", "application/wasm"),
    ],
)
def test_scripts_have_correct_file_type(client: TestClient, path: str, file_type: str) -> None:
    response = client.get(f"/static/{path}")
    assert response.headers["content-type"].startswith(file_type)


def test_pages_block_other_servers(client: TestClient) -> None:
    policy = client.get("/login").headers["content-security-policy"]
    assert "default-src 'self'" in policy
    assert "http" not in policy
