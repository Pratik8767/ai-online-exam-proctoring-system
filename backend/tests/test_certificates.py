"""Certificate and verification tests."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core import network
from app.core.config import settings
from app.core.database import utc_now
from app.models import Certificate, Subject, User, UserRole
from app.schemas.certificate import CertificateDetails
from app.services.certificate_pdf_service import create_certificate_pdf
from app.services.certificate_service import clean_code, create_code
from conftest import LoginAs
from exam_helpers import ExamTaker, publish_paper


@pytest.fixture
def teacher(login_as: LoginAs) -> TestClient:
    return login_as(UserRole.TEACHER)


@pytest.fixture
def taker(
    teacher: TestClient, login_as: LoginAs, subject: Subject, users: dict[UserRole, User]
) -> ExamTaker:
    exam_id = publish_paper(teacher, subject.id, [users[UserRole.STUDENT].id])
    return ExamTaker(login_as(UserRole.STUDENT), exam_id)


def finish(teacher: TestClient, taker: ExamTaker, passes: bool) -> str:
    """Submit and publish. Return the address of the certificate."""
    if passes:
        taker.answer("Single", ["7"])
        taker.answer("Multiple", ["A", "B"])
    taker.submit()
    exam_id = teacher.get("/api/exams").json()[0]["id"]
    assert teacher.post(f"/api/results/exams/{exam_id}/publish").status_code == 200
    return f"/api/certificates/{taker.state['id']}"


def test_certificate_can_be_verified_by_anyone(
    teacher: TestClient, taker: ExamTaker, client: TestClient, db: Session
) -> None:
    path = finish(teacher, taker, passes=True)
    response = taker.client.get(path)
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")
    assert taker.client.get(path).status_code == 200
    code = db.query(Certificate).one().code

    page = client.get(f"/verify/{code}")
    assert page.status_code == 200
    assert "This certificate is valid" in page.text
    assert "Test student" in page.text
    assert "@example.com" not in page.text
    typed = client.get("/verify", params={"code": f" {code.lower().replace('-', ' ')} "})
    assert typed.headers["location"] == f"/verify/{code}"


@pytest.mark.parametrize("code", ["ABCD-EFGH-2345", "unknown", "%3Cscript%3Ealert(1)"])
def test_made_up_code_is_not_valid(client: TestClient, code: str) -> None:
    page = client.get(f"/verify/{code}")
    assert page.status_code == 404
    assert "Not valid" in page.text
    assert "<script>alert" not in page.text


def test_code_with_extra_characters_is_not_valid(
    teacher: TestClient, taker: ExamTaker, client: TestClient, db: Session
) -> None:
    taker.client.get(finish(teacher, taker, passes=True))
    code = db.query(Certificate).one().code
    assert client.get(f"/verify/{code}A").status_code == 404


def test_failed_student_gets_no_certificate(teacher: TestClient, taker: ExamTaker) -> None:
    assert taker.client.get(f"/api/certificates/{taker.state['id']}").status_code == 404
    path = finish(teacher, taker, passes=False)
    assert taker.client.get(path).status_code == 409


def test_codes_are_random_and_clean() -> None:
    codes = {create_code() for _ in range(200)}
    assert len(codes) == 200
    assert all(clean_code(code) == code and len(code) == 14 for code in codes)


def test_public_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(network, "find_network_address", lambda: "192.168.1.5")
    assert network.get_public_url("http://localhost:8000/") == "http://192.168.1.5:8000"
    assert network.get_public_url("http://127.0.0.1/") == "http://192.168.1.5"
    assert network.get_public_url("https://exam.example.com/") == "https://exam.example.com"
    monkeypatch.setattr(settings, "public_url", "https://my.example/")
    assert network.get_public_url("http://localhost:8000/") == "https://my.example"


def test_long_text_fits_on_the_certificate() -> None:
    certificate = CertificateDetails(
        code="ABCD-EFGH-2345", student_name="W" * 100, exam_title="M" * 200,
        subject_name="S" * 100, percentage=100, exam_date=utc_now(), issued_at=utc_now(),
    )  # fmt: skip
    assert create_certificate_pdf(certificate, "http://x/verify/A").startswith(b"%PDF")
