"""Work that the server repeats while it is running."""

import asyncio
import logging

from fastapi.concurrency import run_in_threadpool

from app.core.database import SessionLocal
from app.services.attempt_service import submit_expired_attempts

CHECK_INTERVAL_SECONDS = 10

logger = logging.getLogger(__name__)


def submit_expired_once() -> None:
    """Submit every attempt whose time is over."""
    with SessionLocal() as db:
        submit_expired_attempts(db)


async def submit_expired_regularly() -> None:
    """Close expired exams even if the student's browser is closed."""
    while True:
        try:
            await run_in_threadpool(submit_expired_once)
        except Exception:
            # One failure must not stop later checks.
            logger.exception("Expired attempts could not be submitted")
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)
