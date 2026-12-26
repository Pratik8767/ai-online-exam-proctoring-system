"""The WebSocket that shows violations on the teacher's screen at once."""

from urllib.parse import urlsplit

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from fastapi.concurrency import run_in_threadpool

from app.core.database import SessionLocal
from app.core.dependencies import LOGIN_COOKIE, get_optional_user
from app.core.errors import AppError
from app.models import UserRole
from app.services.exam_service import get_own_exam
from app.websocket.connections import connections

router = APIRouter()


def is_same_site(socket: WebSocket) -> bool:
    """Reject other websites. Browsers do not protect WebSockets from them."""
    origin = socket.headers.get("origin", "")
    return bool(origin) and urlsplit(origin).netloc == socket.headers.get("host")


def may_watch(exam_id: int, token: str | None) -> bool:
    """Allow only the teacher who owns the exam."""
    with SessionLocal() as db:
        user = get_optional_user(db, token)
        if user is None or user.role != UserRole.TEACHER:
            return False
        try:
            get_own_exam(db, exam_id, user)
        except AppError:
            return False
        return True


@router.websocket("/ws/monitoring/{exam_id}")
async def watch_exam(socket: WebSocket, exam_id: int) -> None:
    """Keep the connection open until the teacher leaves the page."""
    token = socket.cookies.get(LOGIN_COOKIE)
    if not is_same_site(socket) or not await run_in_threadpool(may_watch, exam_id, token):
        await socket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await socket.accept()
    connections.add(exam_id, socket)
    try:
        while True:
            await socket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        connections.remove(exam_id, socket)
