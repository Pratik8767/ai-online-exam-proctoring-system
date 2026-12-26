"""Keeps the open monitoring pages of every exam.

The list lives in memory, so the application must run as a single process.
"""

from collections import defaultdict
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect


class MonitoringConnections:
    """Sends messages to all teachers' pages that watch an exam."""

    def __init__(self) -> None:
        self.sockets: dict[int, set[WebSocket]] = defaultdict(set)

    def add(self, exam_id: int, socket: WebSocket) -> None:
        self.sockets[exam_id].add(socket)

    def remove(self, exam_id: int, socket: WebSocket) -> None:
        self.sockets[exam_id].discard(socket)
        if not self.sockets[exam_id]:
            del self.sockets[exam_id]

    async def broadcast(self, exam_id: int, message: dict[str, Any]) -> None:
        """Send the message to every page. A page that just closed is skipped."""
        for socket in list(self.sockets.get(exam_id, ())):
            try:
                await socket.send_json(message)
            except (WebSocketDisconnect, RuntimeError):
                continue


connections = MonitoringConnections()
