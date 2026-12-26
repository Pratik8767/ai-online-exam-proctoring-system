"""Violation, trust score, monitoring and decision tests."""

from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from starlette.websockets import WebSocketDisconnect

from app.core.database import utc_now
from app.main import app
from app.models import Attempt, Exam, Subject, User, UserRole, Violation
from conftest import PASSWORD, LoginAs, login
from exam_helpers import ExamTaker, publish_paper

ORIGIN = {"origin": "http://testserver"}


@pytest.fixture
def teacher(login_as: LoginAs) -> TestClient:
    return login_as(UserRole.TEACHER)


@pytest.fixture
def exam_id(teacher: TestClient, subject: Subject, users: dict[UserRole, User]) -> int:
    return publish_paper(teacher, subject.id, [users[UserRole.STUDENT].id])


@pytest.fixture
def taker(login_as: LoginAs, exam_id: int) -> ExamTaker:
    return ExamTaker(login_as(UserRole.STUDENT), exam_id)


def end_cooldown(db: Session) -> None:
    """Make all saved violations look older than the cooldown."""
    for violation in db.query(Violation):
        violation.occurred_at -= timedelta(seconds=11)
    db.commit()


def get_attempt(db: Session) -> Attempt:
    db.expire_all()
    return db.query(Attempt).one()


@pytest.mark.parametrize(
    ("violation_type", "expected_score"),
    [
        ("tab_switch", 90),
        ("fullscreen_exit", 90),
        ("multiple_faces", 85),
        ("face_missing", 95),
        ("copy_paste", 95),
    ],
)
def test_deductions(
    taker: ExamTaker, db: Session, violation_type: str, expected_score: int
) -> None:
    assert taker.report(violation_type).json() == {"is_counted": True}
    assert get_attempt(db).trust_score == expected_score


def test_cooldown_applies_per_type(taker: ExamTaker, db: Session) -> None:
    replies = [taker.report("tab_switch").json()["is_counted"] for _ in range(3)]
    assert replies == [True, False, False]
    assert taker.report("copy_paste").json()["is_counted"] is True
    assert get_attempt(db).trust_score == 85

    end_cooldown(db)
    assert taker.report("tab_switch").json()["is_counted"] is True
    assert get_attempt(db).trust_score == 75


def test_trust_score_is_never_negative(taker: ExamTaker, db: Session) -> None:
    for _ in range(8):
        taker.report("multiple_faces")
        end_cooldown(db)
    assert get_attempt(db).trust_score == 0


def test_camera_violations_need_proctoring(taker: ExamTaker, db: Session, exam_id: int) -> None:
    db.get(Exam, exam_id).proctoring_enabled = False
    db.commit()
    assert taker.report("face_missing").status_code == 400
    assert taker.report("tab_switch").status_code == 200


def test_reports_need_an_open_attempt(taker: ExamTaker, db: Session) -> None:
    assert taker.report("phone").status_code == 422
    taker.submit()
    assert taker.report("tab_switch").json()["code"] == "attempt_closed"
    assert taker.send_heartbeat().json()["code"] == "attempt_closed"
    assert get_attempt(db).trust_score == 100


def test_monitoring_state(
    teacher: TestClient, other_teacher: TestClient, taker: ExamTaker, exam_id: int, db: Session
) -> None:
    path = f"/api/monitoring/exams/{exam_id}"
    taker.answer("Single", ["7"])
    taker.report("tab_switch")

    state = teacher.get(path).json()

    student = state["students"][0]
    assert (student["is_online"], student["answered_count"]) == (True, 1)
    assert (student["violation_count"], student["trust_score"]) == (1, 90)
    assert state["alerts"][0]["type"] == "tab_switch"
    assert other_teacher.get(path).status_code == 404

    get_attempt(db).last_seen_at = utc_now() - timedelta(seconds=30)
    db.commit()
    assert teacher.get(path).json()["students"][0]["is_online"] is False
    assert taker.send_heartbeat().status_code == 200
    assert teacher.get(path).json()["students"][0]["is_online"] is True


@pytest.fixture
def live_client() -> Iterator[TestClient]:
    """One running application, so requests and WebSockets share an event loop."""
    with TestClient(app) as client:
        yield client


def get_cookie(client: TestClient) -> dict[str, str]:
    return {"cookie": f"access_token={client.cookies['access_token']}"}


def test_teacher_receives_alert_over_websocket(
    live_client: TestClient, teacher: TestClient, taker: ExamTaker, exam_id: int
) -> None:
    url = f"/ws/monitoring/{exam_id}"
    student_cookie = get_cookie(taker.client)
    body = {"session_token": taker.state["session_token"], "type": "tab_switch"}
    with live_client.websocket_connect(url, headers=ORIGIN | get_cookie(teacher)) as socket:
        path = f"{taker.path}/violations"
        for _ in range(2):
            assert live_client.post(path, json=body, headers=student_cookie).status_code == 200
        body["type"] = "copy_paste"
        live_client.post(path, json=body, headers=student_cookie)

        alerts = [socket.receive_json(), socket.receive_json()]

    assert [alert["type"] for alert in alerts] == ["tab_switch", "copy_paste"]
    assert [alert["trust_score"] for alert in alerts] == [90, 85]
    assert alerts[0]["student_name"] == "Test student"


def test_websocket_access(
    live_client: TestClient,
    login_as: LoginAs,
    teacher: TestClient,
    other_teacher: TestClient,
    exam_id: int,
) -> None:
    teacher_cookie = get_cookie(teacher)
    refused = [
        ORIGIN,
        teacher_cookie,
        teacher_cookie | {"origin": "http://evil.example"},
        ORIGIN | get_cookie(other_teacher),
        ORIGIN | get_cookie(login_as(UserRole.STUDENT)),
        ORIGIN | get_cookie(login_as(UserRole.ADMIN)),
    ]
    for headers in refused:
        with pytest.raises(WebSocketDisconnect):
            with live_client.websocket_connect(f"/ws/monitoring/{exam_id}", headers=headers):
                pass


def lower_trust(taker: ExamTaker, db: Session) -> None:
    for _ in range(3):
        taker.report("multiple_faces")
        end_cooldown(db)


def set_decision(teacher: TestClient, taker: ExamTaker, decision: str, note: str = ""):
    path = f"/api/reviews/attempts/{taker.state['id']}/decision"
    return teacher.put(path, json={"decision": decision, "note": note})


def test_low_trust_needs_a_decision_before_publishing(
    teacher: TestClient, taker: ExamTaker, exam_id: int, db: Session
) -> None:
    lower_trust(taker, db)
    assert set_decision(teacher, taker, "cleared").status_code == 409
    taker.submit()
    path = f"/api/results/exams/{exam_id}/publish"
    assert "decision" in teacher.post(path).json()["detail"]
    report = teacher.get(f"/api/reviews/attempts/{taker.state['id']}/proctoring").json()
    assert (report["trust_score"], report["needs_decision"]) == (55, True)
    assert len(report["violations"]) == 3

    assert set_decision(teacher, taker, "cleared").json()["needs_decision"] is False

    assert teacher.post(path).json()["rows"][0]["rank"] == 1
    assert set_decision(teacher, taker, "pending").status_code == 409


def test_disqualified_student_gets_no_rank(
    teacher: TestClient, taker: ExamTaker, exam_id: int
) -> None:
    for text, options in (("Single", ["7"]), ("Multiple", ["A", "B"])):
        taker.answer(text, options)
    taker.submit()
    assert set_decision(teacher, taker, "disqualified").status_code == 400
    assert set_decision(teacher, taker, "disqualified", "Used a phone").status_code == 200

    row = teacher.post(f"/api/results/exams/{exam_id}/publish").json()["rows"][0]

    assert (row["rank"], row["is_passed"], row["decision"]) == (None, False, "disqualified")
    result = taker.client.get(f"/api/results/{taker.state['id']}").json()
    assert (result["is_disqualified"], result["ranked_count"]) == (True, 0)
    assert taker.client.get(f"/api/results/{taker.state['id']}/scorecard").status_code == 200


def test_other_teacher_cannot_decide(
    other_teacher: TestClient, taker: ExamTaker, client: TestClient
) -> None:
    taker.submit()
    path = f"/api/reviews/attempts/{taker.state['id']}/proctoring"
    assert other_teacher.get(path).status_code == 404
    assert set_decision(other_teacher, taker, "cleared").status_code == 404
    login(client, "student@example.com", PASSWORD)
    assert client.get(path).status_code == 403
